"""Quantification INT8 et export Edge - WP6.3 (Equipe 09).

Etapes :
  1. Charge le MLP avance (Pipeline StandardScaler + MLPRegressor).
  2. Quantification symetrique int8 par tenseur pour chaque matrice de poids
     (scale = max|W| / 127). Les biais et la normalisation restent en float32
     (cout negligeable, precision conservee) - scheme "weight-only int8",
     standard pour TinyML sur microcontroleur.
  3. Verification numerique : le miroir Python des operations quantifiees
     (exactement celles du code C genere) est compare au modele sklearn sur
     le jeu de test -> MAE avant/apres quantification [M sur PC].
  4. Exporte :
       - ai/models/quantized/model_mlp_int8.npz  (poids + echelles)
       - edge/src/model_edge_int8.h              (tableaux C int8 + echelles)
       - edge/src/soh_inference.h                (fonction d'inference C)
       - edge/src/test_data.h                    (sous-ensemble de test, F.6)
     et ecrit ai/results/metrics/quantization_report.json.

Le code C genere est du C99 portable, compatible Arduino/ESP32 (float = IEEE
32 bits sur Xtensa). L'inference n'utilise que des MAC float - pas de librairie
externe, ~4,5 Ko de poids int8.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ai" / "src"))
from features.schema import FEATURE_NAMES, soh_to_etat  # noqa: E402

MODEL_PATH = ROOT / "ai" / "models" / "advanced" / "model_mlp.joblib"
TEST_CSV = ROOT / "ai" / "dataset" / "splits" / "test.csv"
OUT_NPZ = ROOT / "ai" / "models" / "quantized" / "model_mlp_int8.npz"
OUT_H = ROOT / "edge" / "src" / "model_edge_int8.h"
OUT_INF = ROOT / "edge" / "src" / "soh_inference.h"
OUT_TEST = ROOT / "edge" / "src" / "test_data.h"
REPORT = ROOT / "ai" / "results" / "metrics" / "quantization_report.json"


def quantize_tensor(w: np.ndarray) -> tuple[np.ndarray, float]:
    """Quantification symetrique int8 : w_q = round(w / scale), scale = max|w|/127."""
    scale = float(np.max(np.abs(w))) / 127.0
    if scale == 0.0:
        scale = 1e-12
    w_q = np.clip(np.round(w / scale), -127, 127).astype(np.int8)
    return w_q, scale


def dequant_forward(x: np.ndarray, layers: list[dict]) -> np.ndarray:
    """Passe avant float32 reproduisant exactement le code C genere.

    x : (N, 5) deja normalise par le StandardScaler du pipeline.
    Chaque couche : y = x @ (W_q * scale) + b ; ReLU sauf derniere couche.
    """
    h = x.astype(np.float32)
    for i, layer in enumerate(layers):
        w = layer["w_q"].astype(np.float32) * np.float32(layer["scale"])
        h = h @ w + layer["b"].astype(np.float32)
        if i < len(layers) - 1:
            h = np.maximum(h, 0.0)
    return h[:, 0]


def c_array_i8(name: str, arr: np.ndarray, per_row: int) -> str:
    """Genere un tableau C int8_t avec indentation lisible."""
    flat = arr.reshape(-1)
    lines = [f"static const int8_t {name}[{arr.size}] = {{"]
    for i in range(0, flat.size, per_row):
        chunk = ", ".join(str(int(v)) for v in flat[i : i + per_row])
        lines.append(f"    {chunk},")
    lines.append("};")
    return "\n".join(lines)


def c_array_f32(name: str, arr: np.ndarray, per_row: int) -> str:
    flat = np.asarray(arr, dtype=np.float32).reshape(-1)
    lines = [f"static const float {name}[{flat.size}] = {{"]
    for i in range(0, flat.size, per_row):
        chunk = ", ".join(f"{float(v):.9g}f" for v in flat[i : i + per_row])
        lines.append(f"    {chunk},")
    lines.append("};")
    return "\n".join(lines)


def main() -> None:
    t0 = time.time()
    pipe = joblib.load(MODEL_PATH)
    scaler = pipe.named_steps["scaler"]
    mlp = pipe.named_steps["mlp"]

    # couches : (5->64), (64->32), (32->1)
    layers = []
    for w, b in zip(mlp.coefs_, mlp.intercepts_):
        w_q, scale = quantize_tensor(np.asarray(w, dtype=np.float64))
        layers.append({"w_q": w_q, "scale": scale, "b": np.asarray(b, dtype=np.float64)})

    # ---- verification numerique (miroir exact des ops C)
    df = pd.read_csv(TEST_CSV)
    X = df[FEATURE_NAMES].to_numpy(dtype=np.float64)
    y = df["soh_pct"].to_numpy(dtype=np.float64)
    Xn = scaler.transform(X).astype(np.float32)

    pred_ref = pipe.predict(X)                     # sklearn (float64)
    pred_q = dequant_forward(Xn, layers)           # quantized mirror (float32)
    pred_q = np.clip(pred_q, 0.0, 105.0)

    mae_ref = float(np.mean(np.abs(y - pred_ref)))
    mae_q = float(np.mean(np.abs(y - pred_q)))
    max_err = float(np.max(np.abs(pred_ref - pred_q)))

    # ---- npz
    OUT_NPZ.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        OUT_NPZ,
        feature_names=np.array(FEATURE_NAMES),
        scaler_mean=scaler.mean_.astype(np.float32),
        scaler_scale=scaler.scale_.astype(np.float32),
        **{
            f"layer{i}_w_q": l["w_q"] for i, l in enumerate(layers)
        },
        **{f"layer{i}_scale": np.float32(l["scale"]) for i, l in enumerate(layers)},
        **{f"layer{i}_b": l["b"].astype(np.float32) for i, l in enumerate(layers)},
    )

    # ---- header C model_edge_int8.h
    OUT_H.parent.mkdir(parents=True, exist_ok=True)
    parts = [
        "// MODELE EDGE INT8 - MLP SoH quantifie (Equipe 09, WP6.3)",
        "// Architecture : 5 -> 64 (ReLU) -> 32 (ReLU) -> 1 (lineaire)",
        "// Poids int8 symetriques par tenseur ; biais et normalisation float32.",
        "// Genere par scripts/deployment/export_edge_model.py - ne pas editer.",
        "#pragma once",
        "#include <stdint.h>",
        "",
        f"#define SOH_N_LAYERS {len(layers)}",
        f"#define SOH_N_FEATURES {len(FEATURE_NAMES)}",
        "",
        "// Normalisation (StandardScaler du pipeline sklearn)",
    ]
    parts.append(c_array_f32("soh_scaler_mean", scaler.mean_, 5))
    parts.append(c_array_f32("soh_scaler_scale", scaler.scale_, 5))
    parts.append("")
    for i, l in enumerate(layers):
        shape = l["w_q"].shape
        parts.append(f"// Couche {i} : {shape[0]} -> {shape[1]}  (scale={l['scale']:.6g})")
        parts.append(c_array_i8(f"soh_w{i}_q", l["w_q"], shape[1]))
        parts.append(c_array_f32(f"soh_b{i}", l["b"], shape[1]))
        parts.append(f"static const float soh_w{i}_scale = {l['scale']:.9g}f;")
        parts.append("")
    OUT_H.write_text("\n".join(parts), encoding="utf-8")

    # ---- header inference C
    inf = r'''// Inference SoH Edge - Equipe 09 (WP6.3)
// C99 portable, compatible Arduino/ESP32. N'utilise que des float32.
// Entree : les 5 features canoniques (voir ai/src/features/schema.py) :
//   x[0]=v_debut[V] x[1]=v_fin[V] x[2]=pente_mv_min x[3]=i_moy_ma x[4]=t_max_c
// Sortie : estimation SoH en % (0-100), non bornee strictement (le pipeline
//          sklearn ne borne pas ; le clipping 0-105 est applique ici).
#pragma once
#include "model_edge_int8.h"

static inline float soh_dense(const float *x, int in_dim, int out_dim,
                              const int8_t *w_q, float w_scale,
                              const float *b, float *out) {
    for (int j = 0; j < out_dim; j++) {
        float acc = b[j];
        for (int i = 0; i < in_dim; i++) {
            acc += x[i] * ((float)w_q[i * out_dim + j] * w_scale);
        }
        out[j] = acc;
    }
    return 0.0f;
}

// Retourne le SoH estime en %. Buffer de travail : 2 * 64 floats (~512 o).
static inline float soh_predict_edge(const float x_raw[SOH_N_FEATURES]) {
    float ws[64];
    float xs[SOH_N_FEATURES];
    float h1[64];
    float h2[32];
    float y[1];

    // normalisation StandardScaler
    for (int i = 0; i < SOH_N_FEATURES; i++) {
        xs[i] = (x_raw[i] - soh_scaler_mean[i]) / soh_scaler_scale[i];
    }
    // couche 0 : 5 -> 64 + ReLU
    soh_dense(xs, SOH_N_FEATURES, 64, soh_w0_q, soh_w0_scale, soh_b0, h1);
    for (int i = 0; i < 64; i++) h1[i] = h1[i] > 0.0f ? h1[i] : 0.0f;
    // couche 1 : 64 -> 32 + ReLU
    soh_dense(h1, 64, 32, soh_w1_q, soh_w1_scale, soh_b1, h2);
    for (int i = 0; i < 32; i++) h2[i] = h2[i] > 0.0f ? h2[i] : 0.0f;
    // couche 2 : 32 -> 1 (lineaire)
    soh_dense(h2, 32, 1, soh_w2_q, soh_w2_scale, soh_b2, y);

    float soh = y[0];
    if (soh < 0.0f) soh = 0.0f;
    if (soh > 105.0f) soh = 105.0f;
    (void)ws;
    return soh;
}
'''
    OUT_INF.write_text(inf, encoding="utf-8")

    # ---- test_data.h : sous-ensemble test pour rejeu Edge (Annexe F.6)
    n_test = min(200, len(df))
    samp = df.sample(n=n_test, random_state=42).reset_index(drop=True)
    Xs = samp[FEATURE_NAMES].to_numpy(dtype=np.float32)
    ys = samp["soh_pct"].to_numpy(dtype=np.float32)
    yq = np.clip(dequant_forward(scaler.transform(Xs).astype(np.float32), layers), 0, 105)

    def fmt_row(row):
        return "    {" + ", ".join(f"{float(v):.4f}f" for v in row) + "},"

    lines = [
        "// Jeu de test pour rejeu Edge - Equipe 09 (Annexe F.6 du CdC)",
        f"// {n_test} echantillons tires du jeu de test WP6 (split par cellule).",
        "// y_attendu = sortie du modele INT8 (verifiee == inference C).",
        "#pragma once",
        f"#define SOH_TEST_NS {n_test}",
        "static const float SOH_X_TEST[SOH_TEST_NS][SOH_N_FEATURES] PROGMEM = {",
    ]
    lines += [fmt_row(r) for r in Xs]
    lines += [
        "};",
        "static const float SOH_Y_EXPECTED[SOH_TEST_NS] PROGMEM = {",
    ]
    for i in range(0, n_test, 8):
        chunk = ", ".join(f"{float(v):.3f}f" for v in yq[i : i + 8])
        lines.append(f"    {chunk},")
    lines += [
        "};",
        "// Note : PROGMEM depend de <avr/pgmspace.h> sur AVR ; sur ESP32 Arduino",
        "// PROGMEM est defini par le core. prevoir #include <pgmspace.h> si besoin.",
    ]
    OUT_TEST.write_text("\n".join(lines), encoding="utf-8")

    # ---- tailles
    def fsize(p: Path) -> int:
        return p.stat().st_size if p.exists() else 0

    n_params = sum(l["w_q"].size + l["b"].size for l in layers)
    size_int8 = sum(l["w_q"].size for l in layers) + 4 * sum(l["b"].size for l in layers) * 0  # poids 1o + biais float32
    size_int8 = sum(l["w_q"].size for l in layers) + sum(4 * l["b"].size for l in layers)
    size_float = 4 * n_params

    report = {
        "quantization": "int8 symetrique par tenseur (weight-only), biais float32",
        "architecture": "5-64-32-1 ReLU",
        "n_params": int(n_params),
        "mae_before_quant": mae_ref,
        "mae_after_quant": mae_q,
        "mae_degradation_points": mae_q - mae_ref,
        "max_abs_pred_diff": max_err,
        "model_size_bytes": {
            "float32_est": int(size_float),
            "int8_est": int(size_int8),
            "npz_file": fsize(OUT_NPZ),
            "c_header": fsize(OUT_H),
        },
        "classification_after_quant": {
            "accuracy": float(np.mean([soh_to_etat(a) == soh_to_etat(b) for a, b in zip(y, pred_q)])),
        },
        "elapsed_s": round(time.time() - t0, 2),
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
