"""Entrainement et evaluation des modeles SoH - WP6.2 (Equipe 09).

Modeles :
  - Baseline : RandomForestRegressor (robuste, little data) + LinearRegression
    a titre de reference simple.
  - Avance   : MLPRegressor (petit reseau dense) sur features standardisees,
    embarque dans un sklearn Pipeline (StandardScaler + MLP) pour que le meme
    objet joblib soit utilisable tel quel par fog_service.py et cloud/app.py.

Cible : soh_pct (0-100). Metriques : MAE, RMSE, R2 sur le jeu de test
(split par cellule, anti-fuite). Classification saine/degradee/morte avec les
seuils du systeme (80 / 50 %, cf. ai/src/features/schema.py).

Sorties :
  ai/models/baseline/model_rf.joblib, model_linear.joblib
  ai/models/advanced/model_mlp.joblib        (Pipeline scaler+MLP)
  ai/models/metadata/*.json
  ai/results/metrics/*.json|csv
  ai/results/figures/*.png
  ai/results/predictions/test_predictions.csv
  fog/models/model_fog.joblib   (copie du MLP pour le scenario S2)
  cloud/models/model_cloud.joblib (copie du MLP pour le scenario S1)
"""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
)
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ai" / "src"))
from features.schema import FEATURE_NAMES, soh_to_etat  # noqa: E402

DATA = ROOT / "ai" / "dataset" / "splits"
MODELS = ROOT / "ai" / "models"
RESULTS = ROOT / "ai" / "results"
RANDOM_STATE = 42


def load_split(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / f"{name}.csv")


def xy(df: pd.DataFrame):
    return df[FEATURE_NAMES].to_numpy(dtype=np.float64), df["soh_pct"].to_numpy(dtype=np.float64)


def regression_metrics(y_true, y_pred) -> dict:
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(mean_squared_error(y_true, y_pred) ** 0.5),
        "r2": float(r2_score(y_true, y_pred)),
        "mae_pct_of_range": float(mean_absolute_error(y_true, y_pred) / (y_true.max() - y_true.min()) * 100),
    }


def classification_metrics(y_true, y_pred) -> dict:
    yt = np.array([soh_to_etat(v) for v in y_true])
    yp = np.array([soh_to_etat(v) for v in y_pred])
    labels = ["saine", "degradee", "morte"]
    return {
        "accuracy": float(accuracy_score(yt, yp)),
        "precision_macro": float(precision_score(yt, yp, labels=labels, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(yt, yp, labels=labels, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(yt, yp, labels=labels, average="macro", zero_division=0)),
        "confusion_matrix": confusion_matrix(yt, yp, labels=labels).tolist(),
        "labels": labels,
    }


def main() -> None:
    t0 = time.time()
    train, val, test = load_split("train"), load_split("val"), load_split("test")
    Xtr, ytr = xy(train)
    Xva, yva = xy(val)
    Xte, yte = xy(test)
    print(f"train={len(train)} val={len(val)} test={len(test)}")

    out_metrics: dict = {"features": FEATURE_NAMES, "random_state": RANDOM_STATE, "models": {}}

    # ---------------- baseline : Regression Lineaire + Random Forest
    lin = LinearRegression()
    lin.fit(Xtr, ytr)
    pred_lin = lin.predict(Xte)
    out_metrics["models"]["linear_regression"] = {
        "type": "LinearRegression",
        "role": "reference_simple",
        "test": regression_metrics(yte, pred_lin),
        "classification": classification_metrics(yte, pred_lin),
    }

    rf = RandomForestRegressor(
        n_estimators=200,
        max_depth=14,
        min_samples_leaf=2,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    rf.fit(Xtr, ytr)
    pred_rf = rf.predict(Xte)
    out_metrics["models"]["random_forest"] = {
        "type": "RandomForestRegressor",
        "role": "baseline",
        "params": {"n_estimators": 200, "max_depth": 14, "min_samples_leaf": 2},
        "test": regression_metrics(yte, pred_rf),
        "val": regression_metrics(yva, rf.predict(Xva)),
        "classification": classification_metrics(yte, pred_rf),
        "n_nodes_total": int(sum(t.tree_.node_count for t in rf.estimators_)),
    }
    joblib.dump(rf, MODELS / "baseline" / "model_rf.joblib")
    joblib.dump(lin, MODELS / "baseline" / "model_linear.joblib")

    # ---------------- avance : MLP (Pipeline StandardScaler + MLP)
    mlp = Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "mlp",
                MLPRegressor(
                    hidden_layer_sizes=(64, 32),
                    activation="relu",
                    solver="adam",
                    alpha=1e-4,
                    learning_rate_init=1e-3,
                    batch_size=64,
                    max_iter=1500,
                    early_stopping=True,
                    validation_fraction=0.15,
                    n_iter_no_change=60,
                    random_state=RANDOM_STATE,
                ),
            ),
        ]
    )
    mlp.fit(Xtr, ytr)
    pred_mlp = mlp.predict(Xte)
    pred_mlp_val = mlp.predict(Xva)
    n_iter = mlp.named_steps["mlp"].n_iter_
    out_metrics["models"]["mlp"] = {
        "type": "MLPRegressor(64,32)+StandardScaler",
        "role": "advanced",
        "params": {
            "hidden_layer_sizes": [64, 32],
            "activation": "relu",
            "alpha": 1e-4,
            "learning_rate_init": 1e-3,
            "max_iter": 1500,
            "early_stopping": True,
            "n_iter_no_change": 60,
            "n_iter_converged": int(n_iter),
        },
        "test": regression_metrics(yte, pred_mlp),
        "val": regression_metrics(yva, pred_mlp_val),
        "classification": classification_metrics(yte, pred_mlp),
        "n_params": int(sum(c.size for c in mlp.named_steps["mlp"].coefs_) + sum(b.size for b in mlp.named_steps["mlp"].intercepts_)),
    }
    joblib.dump(mlp, MODELS / "advanced" / "model_mlp.joblib")

    # ---------------- deploiement Fog (S2) et Cloud (S1) : meme MLP avance
    shutil.copy2(MODELS / "advanced" / "model_mlp.joblib", ROOT / "fog" / "models" / "model_fog.joblib")
    shutil.copy2(MODELS / "advanced" / "model_mlp.joblib", ROOT / "cloud" / "models" / "model_cloud.joblib")

    # ---------------- predictions + metrics
    pred_df = test[["cell_id", "test_id", "soh_pct"]].copy()
    pred_df["soh_pred_rf"] = np.round(pred_rf, 2)
    pred_df["soh_pred_mlp"] = np.round(pred_mlp, 2)
    pred_df["soh_pred_linear"] = np.round(pred_lin, 2)
    pred_df["etat_reel"] = [soh_to_etat(v) for v in yte]
    pred_df["etat_pred_mlp"] = [soh_to_etat(v) for v in pred_mlp]
    RESULTS.joinpath("predictions").mkdir(parents=True, exist_ok=True)
    pred_df.to_csv(RESULTS / "predictions" / "test_predictions.csv", index=False)

    RESULTS.joinpath("metrics").mkdir(parents=True, exist_ok=True)
    (RESULTS / "metrics" / "wp6_metrics.json").write_text(json.dumps(out_metrics, indent=2), encoding="utf-8")
    rows = []
    for name, m in out_metrics["models"].items():
        rows.append(
            {
                "model": name,
                "role": m["role"],
                "MAE": round(m["test"]["mae"], 3),
                "RMSE": round(m["test"]["rmse"], 3),
                "R2": round(m["test"]["r2"], 4),
                "acc_etat": round(m["classification"]["accuracy"], 4),
                "f1_macro": round(m["classification"]["f1_macro"], 4),
            }
        )
    pd.DataFrame(rows).to_csv(RESULTS / "metrics" / "model_comparison.csv", index=False)

    # ---------------- figures
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig_dir = RESULTS / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    # 1. y_true vs y_pred (meilleurs modeles)
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    for ax, (name, pred) in zip(axes, [("Random Forest (baseline)", pred_rf), ("MLP (avance)", pred_mlp)]):
        ax.scatter(yte, pred, s=12, alpha=0.5)
        ax.plot([0, 105], [0, 105], "r--", lw=1)
        mae = mean_absolute_error(yte, pred)
        ax.set_title(f"{name}\nMAE = {mae:.2f} %")
        ax.set_xlabel("SoH reel (%)"); ax.set_ylabel("SoH predit (%)")
        ax.set_xlim(40, 105); ax.set_ylim(40, 105)
    fig.suptitle("WP6 - Prediction SoH vs verite terrain (jeu de test)")
    fig.tight_layout()
    fig.savefig(fig_dir / "soh_pred_vs_true.png", dpi=130)
    plt.close(fig)

    # 2. distribution des residus MLP
    resid = yte - pred_mlp
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(resid, bins=40, color="steelblue", edgecolor="k")
    ax.axvline(0, color="r", ls="--")
    ax.set_title(f"Residus MLP - test (MAE={mean_absolute_error(yte,pred_mlp):.2f} %, RMSE={mean_squared_error(yte,pred_mlp)**0.5:.2f} %)")
    ax.set_xlabel("Erreur (reel - predit) en points de SoH"); ax.set_ylabel("Nombre")
    fig.tight_layout(); fig.savefig(fig_dir / "mlp_residuals.png", dpi=130); plt.close(fig)

    # 3. matrice de confusion (etat_cellule)
    yt = np.array([soh_to_etat(v) for v in yte])
    yp = np.array([soh_to_etat(v) for v in pred_mlp])
    labels = ["saine", "degradee", "morte"]
    cm = confusion_matrix(yt, yp, labels=labels)
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    im = ax.imshow(cm, cmap="Blues")
    for i in range(3):
        for j in range(3):
            ax.text(j, i, cm[i, j], ha="center", va="center", color="white" if cm[i, j] > cm.max()/2 else "black")
    ax.set_xticks(range(3), labels); ax.set_yticks(range(3), labels)
    ax.set_xlabel("Predit"); ax.set_ylabel("Reel"); ax.set_title("Matrice de confusion - etat_cellule (MLP)")
    fig.tight_layout(); fig.savefig(fig_dir / "confusion_matrix_mlp.png", dpi=130); plt.close(fig)

    # 4. comparaison metriques
    fig, ax = plt.subplots(figsize=(8, 4.5))
    names = ["Lineaire", "Random\nForest", "MLP"]
    maes = [out_metrics["models"][k]["test"]["mae"] for k in ["linear_regression", "random_forest", "mlp"]]
    ax.bar(names, maes, color=["#bbb", "#4C9BE8", "#E8744C"])
    for i, v in enumerate(maes):
        ax.text(i, v + 0.1, f"{v:.2f}", ha="center")
    ax.set_ylabel("MAE SoH (points)"); ax.set_title("Comparaison baseline vs avance - MAE sur test")
    fig.tight_layout(); fig.savefig(fig_dir / "mae_comparison.png", dpi=130); plt.close(fig)

    # 5. EDA dataset : distribution SoH + correlation features
    all_df = pd.concat([train, val, test])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].hist(all_df["soh_pct"], bins=40, color="seagreen", edgecolor="k")
    axes[0].set_title(f"Distribution SoH ({len(all_df)} echantillons)"); axes[0].set_xlabel("SoH (%)")
    corr = all_df[FEATURE_NAMES + ["soh_pct"]].corr()["soh_pct"].drop("soh_pct")
    axes[1].barh(corr.index, corr.values, color="darkorange")
    axes[1].axvline(0, color="k", lw=0.8)
    axes[1].set_title("Correlation de Pearson feature / SoH"); axes[1].set_xlabel("r")
    fig.tight_layout(); fig.savefig(fig_dir / "dataset_eda.png", dpi=130); plt.close(fig)

    meta = {
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "train_s": round(time.time() - t0, 1),
        "models": {
            "mlp_pipeline": "ai/models/advanced/model_mlp.joblib",
            "mlp_fog": "fog/models/model_fog.joblib",
            "mlp_cloud": "cloud/models/model_cloud.joblib",
            "rf_baseline": "ai/models/baseline/model_rf.joblib",
        },
        "best_model": "mlp",
    }
    (MODELS / "metadata" / "training_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    print(json.dumps({k: v["test"] for k, v in out_metrics["models"].items()}, indent=2))
    print(f"termine en {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
