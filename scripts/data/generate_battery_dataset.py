"""Generateur du jeu de donnees SoH - Equipe 09 (WP6.1).

IMPORTANT - DONNEES 100 % SIMULEES, AUCUNE MESURE REELLE.

Le banc physique de l'equipe n'a produit que quelques tests Wokwi a
potentiometres (non utilisables pour l entrainement, cf. docs/wp3/donnees).
Aucun jeu de decharges reelles n'est disponible dans le projet. Conforme au
cahier des charges ("jeu public ou genere par la simulation, avec mention
explicite"), ce script simule des decharges de cellules Li-ion avec un modele
physique simplifie et documente :

Modele (par cellule, par test) :
  - Capacite maximale Q_max = SoH * Q_nom, Q_nom = 4800 mAh (valeur du projet).
  - SoH reel tire uniformement dans [SOH_MIN, SOH_MAX] -> label = Q_mesuree/Q_nom.
  - Courbe OCV(soc) : interpolation lineaire d'une table de tensions typiques
    d'une cellule Li-ion 18650 (3,0 V a 0 % -> 4,2 V a 100 %).
  - Tension de sortie : V(t) = OCV(soc(t)) - I*R0 - I*Rpol*(1 - exp(-t/tau))
    avec soc(t) = I*t / Q_max, R0 croissant quand le SoH baisse (vieillissement),
    Rpol/tau modelisant la polarisation de concentration.
  - Echauffement : T(t) = T_amb + k_th * I^2 * R0 * t (auto-echauffement ohmique).
  - Bruit de mesure : gaussian sur V (sigma_v), I (sigma_i), T (sigma_t),
    representatif d'une chaine ADS1115 + conditionnement.
  - Coupure de test a V <= V_CUT = 3.00 V (seuil materiel du banc).
  - Capacite mesuree par comptage de Coulomb : Q = I * t_coupure.

Features (identiques au firmware sketch.ino, fenetre des 180 premieres secondes) :
  v_debut      = V au premier echantillon de la fenetre
  v_fin        = V au 180e echantillon
  pente_mv_min = (v_fin - v_debut) * 1000 / (180/60)
  i_moy_ma     = moyenne du courant sur la fenetre, en mA
  t_max_c      = max temperature sur la fenetre

Sortie : un echantillon par TEST (2 tests par cellule, courants differents)
-> ~1600 echantillons. cell_id permet le split par cellule (anti-fuite).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- parametres
Q_NOM_MAH = 4800.0          # capacite nominale du projet (mAh)
V_CUT = 3.00                # tension de coupure materielle (V)
V_FULL_MIN = 4.10           # tension minimale de depart "pleine charge" (V)
V_FULL_MAX = 4.18
WINDOW_S = 180              # fenetre d'observation du firmware (s)
DT = 1.0                    # echantillonnage 1 Hz

SOH_MIN, SOH_MAX = 0.45, 1.00
N_CELLS = 800               # cellules simulees
TESTS_PER_CELL = 2          # tests par cellule (courants differents)

# Resistance interne a SoH=1 (ohm) : cellule 18650 type ~70 mOh, dispersion
R0_NEW_MEAN, R0_NEW_STD = 0.070, 0.012
R0_AGING_FACTOR = 3.5       # R0_max / R0_new pour une cellule tres usee
R0_CELL_SPREAD = 0.25       # dispersion cellule-a-cellule du facteur vieillissement

# Polarisation (modele RC simplifie) : la resistance de polarisation ET sa
# constante de temps augmentent avec le vieillissement (diffusion degradee).
R_POL_FRAC = 0.35           # Rpol = fraction de R0
TAU_POL_S = (60.0, 150.0)   # constante de temps de polarisation (s) a SoH=1
TAU_AGING_FACTOR = 2.0      # tau_max / tau_new pour une cellule tres usee

# Chauffage : dT ~ K_HEAT * I^2 * R0 ; K_HEAT=250 donne ~1-5 degC sur la
# fenetre 180 s pour I=0,3-0,8 A et R0=0,05-0,25 ohm (plausible, banc ouvert).
K_HEAT = 250.0             # degC par (A^2.ohm) en regime etabli

# Bruit capteurs
SIGMA_V = 0.0025            # V  (ADS1115 187 uV/bit + conditionnement)
SIGMA_I = 0.006             # A  (~6 mA)
SIGMA_T = 0.20              # degC (DS18B20 ~0.5 degC spec, moyennage ameliore)

# Table OCV(soc) typique Li-ion (fraction 0..1 -> V), points de reference
# d'une cellule 18650 (plateau ~3,6-3,7 V au milieu de charge).
OCV_SOC = np.array([0.00, 0.02, 0.05, 0.10, 0.20, 0.40, 0.60, 0.80, 0.90, 0.95, 0.98, 1.00])
OCV_V   = np.array([3.00, 3.30, 3.45, 3.55, 3.62, 3.68, 3.72, 3.85, 4.00, 4.10, 4.16, 4.20])

RNG = np.random.default_rng(20261222)


def ocv(soc: np.ndarray) -> np.ndarray:
    """Tension a vide par interpolation lineaire sur la table OCV."""
    return np.interp(soc, OCV_SOC, OCV_V)


def simulate_test(
    q_max_mah: float,
    r0: float,
    tau_pol: float,
    t_amb: float,
    current_a: float,
    v_start: float,
) -> tuple[pd.Series, float, bool]:
    """Simule une decharge a courant constant jusqu'a V_CUT.

    Retourne (series 1 Hz avec colonnes t_s,v,i,t_c,q_mah, capacite_mAh,
    flag_valide). Le courant est suppose constant (charge active du banc).
    """
    # duree max plausible : Q_max / I + marge pour la zone de cutoff
    # (q_mah = I[A] * t[s] / 3.6)
    t_max_s = q_max_mah * 3.6 / current_a + 600.0
    t = np.arange(0.0, t_max_s, DT)

    q_mah = current_a * t * 1000.0 / 3600.0          # comptage de Coulomb

    r_pol = R_POL_FRAC * r0
    t_c = t_amb + K_HEAT * current_a**2 * r0 * (1.0 - np.exp(-t / 900.0))

    # soc restante : la cellule demarre "pleine" (v_start ~4,10-4,18 V).
    # A t=0 la polarisation est nulle : V(0) = OCV(soc0) - I*R0.
    # On inverse la table OCV pour trouver soc0 tel que V(0) = v_start.
    target_ocv = v_start + current_a * r0
    soc0 = float(np.interp(target_ocv, OCV_V, OCV_SOC))
    soc0 = float(np.clip(soc0, 0.0, 1.0))
    soc = np.clip(soc0 - q_mah / q_max_mah, 0.0, 1.0)
    v = (
        ocv(soc)
        - current_a * r0
        - current_a * r_pol * (1.0 - np.exp(-t / tau_pol))
    )

    # coupure : premier indice ou V <= V_CUT
    below = np.nonzero(v <= V_CUT)[0]
    if below.size == 0:
        return pd.Series(dtype=float), 0.0, False
    i_cut = int(below[0])
    sl = slice(0, i_cut + 1)

    # bruit de mesure (applique apres coupure, sur les grandeurs capteurs)
    rng = RNG
    v_n = v[sl] + rng.normal(0.0, SIGMA_V, size=i_cut + 1)
    i_n = current_a + rng.normal(0.0, SIGMA_I, size=i_cut + 1)
    t_n = t_c[sl] + rng.normal(0.0, SIGMA_T, size=i_cut + 1)
    q_n = np.cumsum(i_n) * DT * 1000.0 / 3600.0  # Ah->mAh via cumsum 1Hz

    df = pd.DataFrame(
        {
            "t_s": t[sl],
            "v": v_n,
            "i_a": i_n,
            "t_c": t_n,
            "q_mah": q_n,
        }
    )
    capacite_mah = float(q_n[-1])
    valide = bool(v_start >= V_FULL_MIN)
    return df, capacite_mah, valide


def extract_window_features(df: pd.DataFrame) -> dict:
    """Extrait les 5 features canoniques sur les WINDOW_S premieres secondes.

    Reproduit la logique du firmware : v_debut = 1er echantillon, v_fin =
    echantillon n=180, pente en mV/min, i_moy en mA, t_max.
    """
    win = df.iloc[: int(WINDOW_S)]
    v_debut = float(win["v"].iloc[0])
    v_fin = float(win["v"].iloc[-1])
    pente_mv_min = (v_fin - v_debut) * 1000.0 / (WINDOW_S / 60.0)
    i_moy_ma = float(win["i_a"].mean()) * 1000.0
    t_max_c = float(win["t_c"].max())
    return {
        "v_debut": round(v_debut, 3),
        "v_fin": round(v_fin, 3),
        "pente_mv_min": round(pente_mv_min, 2),
        "i_moy_ma": round(i_moy_ma, 1),
        "t_max_c": round(t_max_c, 1),
    }


def generate_dataset(n_cells: int = N_CELLS, seed: int = 20261222) -> pd.DataFrame:
    """Genere le jeu de donnees complet (1 ligne par test de decharge)."""
    global RNG
    RNG = np.random.default_rng(seed)

    rows: list[dict] = []
    cell_records: list[dict] = []

    for cell in range(n_cells):
        cell_id = f"sim_cell_{cell:04d}"
        soh_true = float(RNG.uniform(SOH_MIN, SOH_MAX))
        q_max_mah = soh_true * Q_NOM_MAH

        # parametres physiques de la cellule (dispersions realistes)
        r0_new = float(RNG.normal(R0_NEW_MEAN, R0_NEW_STD))
        r0_new = float(np.clip(r0_new, 0.045, 0.11))
        aging_mult = 1.0 + (R0_AGING_FACTOR - 1.0) * (1.0 - soh_true) * (
            1.0 + RNG.normal(0.0, R0_CELL_SPREAD)
        )
        r0 = r0_new * max(aging_mult, 1.0)
        tau_base = float(RNG.uniform(*TAU_POL_S))
        tau_pol = tau_base * (1.0 + (TAU_AGING_FACTOR - 1.0) * (1.0 - soh_true))

        # 2 tests a courants differents (meme cellule -> split de groupe)
        currents = RNG.uniform(0.30, 0.80, size=TESTS_PER_CELL)
        for k, cur in enumerate(currents):
            t_amb = float(RNG.uniform(15.0, 35.0))
            v_start = float(RNG.uniform(V_FULL_MIN, V_FULL_MAX))
            df, q_meas, valide = simulate_test(
                q_max_mah=q_max_mah,
                r0=r0,
                tau_pol=tau_pol,
                t_amb=t_amb,
                current_a=float(cur),
                v_start=v_start,
            )
            if df.empty or len(df) < WINDOW_S + 10:
                continue  # test trop court : echantillon inexploitable
            feats = extract_window_features(df)
            soh_pct = 100.0 * q_meas / Q_NOM_MAH
            rows.append(
                {
                    "cell_id": cell_id,
                    "test_id": f"{cell_id}_t{k}",
                    "soh_pct": round(soh_pct, 2),
                    "soh_true_pct": round(100.0 * soh_true, 2),
                    "q_max_mah": round(q_max_mah, 1),
                    "q_mesuree_mah": round(q_meas, 1),
                    "duree_test_s": int(len(df)),
                    "courant_a": round(float(cur), 3),
                    "t_amb_c": round(t_amb, 1),
                    "r0_ohm": round(r0, 4),
                    "tau_pol_s": round(tau_pol, 1),
                    "v_start": round(v_start, 3),
                    "valide": int(valide),
                    **feats,
                }
            )
        cell_records.append(
            {
                "cell_id": cell_id,
                "soh_true_pct": round(100.0 * soh_true, 2),
                "q_max_mah": round(q_max_mah, 1),
                "r0_ohm": round(r0, 4),
            }
        )

    df_all = pd.DataFrame(rows)
    df_cells = pd.DataFrame(cell_records)
    return df_all, df_cells


def clean_dataset(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Nettoyage documente : NaN, doublons, valeurs physiquement invalides."""
    report = {"n_initial": int(len(df))}
    df = df.copy()

    # 1. valeurs manquantes
    report["n_nan_dropped"] = int(df.isna().any(axis=1).sum())
    df = df.dropna(subset=["v_debut", "v_fin", "pente_mv_min", "i_moy_ma", "t_max_c", "soh_pct"])

    # 2. doublons exacts sur features + label
    feats = ["v_debut", "v_fin", "pente_mv_min", "i_moy_ma", "t_max_c"]
    before = len(df)
    df = df.drop_duplicates(subset=feats + ["soh_pct"])
    report["n_duplicates_dropped"] = before - len(df)

    # 3. validations physiques
    mask = (
        (df["v_debut"] > 3.5) & (df["v_debut"] < 4.3)
        & (df["v_fin"] > 2.9) & (df["v_fin"] < 4.3)
        & (df["v_fin"] <= df["v_debut"] + 0.05)   # pas de recharge en decharge
        & (df["i_moy_ma"] > 50) & (df["i_moy_ma"] < 1200)
        & (df["t_max_c"] > -10) & (df["t_max_c"] < 80)
        & (df["soh_pct"] > 0) & (df["soh_pct"] <= 105)
        & (df["valide"] == 1)
    )
    report["n_invalid_dropped"] = int((~mask).sum())
    df = df[mask].reset_index(drop=True)
    report["n_final"] = int(len(df))
    report["n_cells"] = int(df["cell_id"].nunique())
    return df, report


def main() -> None:
    ap = argparse.ArgumentParser(description="Genere le dataset SoH WP6.1")
    ap.add_argument("--cells", type=int, default=N_CELLS)
    ap.add_argument("--out", type=Path, default=Path("ai/dataset"))
    ap.add_argument("--seed", type=int, default=20261222)
    args = ap.parse_args()

    df_all, df_cells = generate_dataset(n_cells=args.cells, seed=args.seed)
    df_clean, report = clean_dataset(df_all)

    out = args.out
    (out / "raw").mkdir(parents=True, exist_ok=True)
    (out / "processed").mkdir(parents=True, exist_ok=True)
    (out / "splits").mkdir(parents=True, exist_ok=True)

    # raw = donnees avant nettoyage (traçabilite)
    df_all.to_csv(out / "raw" / "discharges_raw.csv", index=False)
    df_cells.to_csv(out / "raw" / "cells_raw.csv", index=False)
    df_clean.to_csv(out / "processed" / "dataset_processed.csv", index=False)

    # split par cellule (anti-fuite) : 70 / 15 / 15
    from sklearn.model_selection import GroupShuffleSplit

    gss = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=42)
    train_idx, tmp_idx = next(gss.split(df_clean, groups=df_clean["cell_id"]))
    gss2 = GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=42)
    val_idx, test_idx = next(gss2.split(df_clean.iloc[tmp_idx], groups=df_clean.iloc[tmp_idx]["cell_id"]))
    tmp_df = df_clean.iloc[tmp_idx].reset_index(drop=True)
    val_idx = tmp_df.index[val_idx]
    test_idx = tmp_df.index[test_idx]

    # index reels dans df_clean
    tmp_positions = df_clean.index[tmp_idx]
    val_pos = tmp_positions[val_idx.to_numpy()]
    test_pos = tmp_positions[test_idx.to_numpy()]

    df_clean.iloc[train_idx].to_csv(out / "splits" / "train.csv", index=False)
    df_clean.loc[val_pos].to_csv(out / "splits" / "val.csv", index=False)
    df_clean.loc[test_pos].to_csv(out / "splits" / "test.csv", index=False)

    meta = {
        "description": "Dataset SoH Li-ion 100% simule (modele physique documente)",
        "synthetic": True,
        "n_cells": int(df_clean["cell_id"].nunique()),
        "n_samples": int(len(df_clean)),
        "cleaning": report,
        "split": {"train": int(len(train_idx)), "val": int(len(val_pos)), "test": int(len(test_pos))},
        "features": ["v_debut", "v_fin", "pente_mv_min", "i_moy_ma", "t_max_c"],
        "target": "soh_pct",
        "seed": args.seed,
        "q_nom_mah": Q_NOM_MAH,
    }
    (out / "processed" / "dataset_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
