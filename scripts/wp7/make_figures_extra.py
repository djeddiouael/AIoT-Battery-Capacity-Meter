"""Genere les figures supplementaires du rapport WP7.

Entrées : ai/results/wp7/bench_all.csv, bench_robustness.csv,
          ai/dataset/splits/test.csv, ai/results/predictions/test_predictions.csv
Sorties : ai/results/wp7/figures/*.png
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
WP7 = ROOT / "ai" / "results" / "wp7"
FIG = WP7 / "figures"
FIG.mkdir(parents=True, exist_ok=True)

BLUE = "#1a3a6b"
GREY = "#888888"
plt.rcParams.update({"font.size": 9, "axes.titlesize": 10})


def load():
    return pd.read_csv(WP7 / "bench_all.csv")


def fig_latency_boxplot(df):
    s3 = df[(df.scenario == "S3") & (df.metric == "latency_puback_ms")].value + 2.317
    data = [
        df[(df.scenario == "S1") & (df.metric == "latency_e2e_ms")].value,
        df[(df.scenario == "S2") & (df.metric == "latency_e2e_ms")].value,
        s3,
    ]
    labels = ["S1 Cloud", "S2 Fog", "S3 Edge"]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    bp = ax.boxplot(data, tick_labels=labels, patch_artist=True, widths=0.5,
                    showmeans=True,
                    meanprops=dict(marker="D", markerfacecolor="red",
                                   markeredgecolor="red", markersize=5))
    for patch in bp["boxes"]:
        patch.set_facecolor("#cfe0f5")
    ax.set_ylabel("Latence E2E (ms)")
    ax.set_yscale("log")
    ax.set_title("Distribution des latences E2E (n=15/scénario, échelle log)")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "latency_boxplot.png", dpi=150)
    plt.close(fig)


def fig_latency_evolution(df):
    fig, ax = plt.subplots(figsize=(8, 3.4))
    colors = {"S1": "#c0392b", "S2": "#1a3a6b", "S3": "#27ae60"}
    for scen in ["S1", "S2", "S3"]:
        d = df[(df.scenario == scen) &
               (df.metric.isin(["latency_e2e_ms", "latency_puback_ms"]))]
        if scen == "S3":
            d = d.assign(value=d.value + 2.317)
        ax.plot(d.seq, d.value, "o-", ms=3, color=colors[scen],
                label=f"{scen} ({d.value.mean():.1f} ms)")
    ax.set_xlabel("Index de la fenêtre de mesure")
    ax.set_ylabel("Latence E2E (ms)")
    ax.set_yscale("log")
    ax.set_title("Évolution de la latence au fil des 15 fenêtres")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "latency_evolution.png", dpi=150)
    plt.close(fig)


def fig_network_breakdown(df):
    scen = ["S1", "S2", "S3"]
    def get(s, m):
        v = df[(df.scenario == s) & (df.metric == m)].value
        return v.iloc[0] if len(v) else 0.0
    fen = [get(s, "net_bytes_fenetre") for s in scen]
    soh = [get(s, "net_bytes_soh") for s in scen]
    x = range(len(scen))
    fig, ax = plt.subplots(figsize=(7, 3.4))
    b1 = ax.bar([i - 0.18 for i in x], fen, width=0.36, label="edge/fenetre",
                color=BLUE)
    b2 = ax.bar([i + 0.18 for i in x], soh, width=0.36, label="résultat SoH / REST",
                color="#7aa0d4")
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 8,
                f"{b.get_height():.0f}", ha="center", fontsize=8)
    ax.set_xticks(list(x), scen)
    ax.set_ylabel("Octets par fenêtre")
    ax.set_title("Détail du volume réseau par scénario")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "network_breakdown.png", dpi=150)
    plt.close(fig)


def fig_robustness_timeline():
    fig, ax = plt.subplots(figsize=(8, 2.6))
    # barre de temps : 0-3 OK, coupure ~12s, 5 msgs pendant, reprise ~30s
    ax.barh(0, 3, left=0, height=0.35, color="#27ae60", label="Broker actif")
    ax.barh(0, 12, left=3, height=0.35, color="#c0392b")
    ax.barh(0, 15, left=15, height=0.35, color="#27ae60")
    ax.annotate("coupure\n12 s", xy=(9, 0), ha="center", fontsize=8,
                color="#c0392b")
    for i in range(5):
        ax.plot(4 + i * 2, 0.32, "v", color="black", ms=5)
    ax.annotate("5 fenêtres publiées\npendant la coupure", xy=(7, 0.55),
                ha="center", fontsize=8)
    ax.annotate("reprise ~30 s\n(5/5 récupérés)", xy=(25, -0.45),
                ha="center", fontsize=8, color="#1a3a6b")
    ax.set_yticks([])
    ax.set_xlabel("Temps (s) — ordre de grandeur")
    ax.set_title("Test de robustesse : coupure broker et reprise")
    ax.set_xlim(0, 40)
    fig.tight_layout()
    fig.savefig(FIG / "robustness_timeline.png", dpi=150)
    plt.close(fig)


def fig_s3_split(df):
    pub = df[(df.scenario == "S3") & (df.metric == "latency_puback_ms")].value
    fig, ax = plt.subplots(figsize=(5.5, 3.2))
    vals = [2.317, pub.mean()]
    labs = ["Inférence int8 ESP32\n(Wokwi, 2,317 ms)", f"Puback MQTT\n({pub.mean():.2f} ms)"]
    ax.bar(labs, vals, color=[BLUE, "#7aa0d4"])
    for i, v in enumerate(vals):
        ax.text(i, v + 0.05, f"{v:.2f} ms", ha="center", fontsize=9)
    ax.set_ylabel("Latence (ms)")
    ax.set_title("Décomposition de la latence S3 Edge")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "s3_latency_split.png", dpi=150)
    plt.close(fig)


def fig_soh_distribution():
    test = pd.read_csv(ROOT / "ai" / "dataset" / "splits" / "test.csv")
    soh = test.soh_pct
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.hist(soh, bins=20, color=BLUE, edgecolor="white", alpha=0.85)
    ax.axvline(80, color="#27ae60", ls="--", lw=1)
    ax.axvline(50, color="#c0392b", ls="--", lw=1)
    ax.text(80, ax.get_ylim()[1] * 0.92, "saine ≥80", color="#27ae60",
            fontsize=8, ha="center")
    ax.text(50, ax.get_ylim()[1] * 0.92, "morte <50", color="#c0392b",
            fontsize=8, ha="center")
    n_s = int((soh >= 80).sum()); n_d = int(((soh >= 50) & (soh < 80)).sum())
    n_m = int((soh < 50).sum())
    ax.set_xlabel("SoH réel (%) — test set, n=240")
    ax.set_ylabel("Nombre de fenêtres")
    ax.set_title(f"Distribution SoH test — saine {n_s} · dégradée {n_d} · morte {n_m}")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "soh_distribution_test.png", dpi=150)
    plt.close(fig)


def fig_tests_summary():
    suites = ["Dataset", "Schéma\nfeatures", "Modèles", "API Cloud",
              "Fog", "MQTT E2E"]
    passed = [6, 6, 6, 8, 4, 0]
    skipped = [0, 0, 0, 0, 0, 1]
    x = range(len(suites))
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    ax.bar(x, passed, color=BLUE, label="passés")
    ax.bar(x, skipped, bottom=passed, color="#c0392b", label="skippés (broker requis)")
    for i, (p, s) in enumerate(zip(passed, skipped)):
        ax.text(i, p + s + 0.15, str(p + s), ha="center", fontsize=9)
    ax.set_xticks(list(x), suites, fontsize=8)
    ax.set_ylabel("Nombre de tests")
    ax.set_title("Campagne pytest : 30 passés / 1 skippé (broker MQTT requis)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "tests_summary.png", dpi=150)
    plt.close(fig)


def copy_quality_figs():
    src = ROOT / "ai" / "results" / "figures"
    for name in ["soh_pred_vs_true.png", "confusion_matrix_mlp.png",
                 "mae_comparison.png"]:
        s = src / name
        if s.exists():
            import shutil
            shutil.copy(s, FIG / name)


if __name__ == "__main__":
    df = load()
    fig_latency_boxplot(df)
    fig_latency_evolution(df)
    fig_network_breakdown(df)
    fig_robustness_timeline()
    fig_s3_split(df)
    fig_soh_distribution()
    fig_tests_summary()
    copy_quality_figs()
    print("Figures WP7 supplémentaires générées :")
    for p in sorted(FIG.glob("*.png")):
        print(" -", p.name)
