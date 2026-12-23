"""Tableau de bord Matplotlib - Equipe 09 (WP5, recree pour WP6).

Lit la base SQLite locale du Fog (fog_battery.db) et produit les courbes
tension / courant / temperature / capacite cumulee + SoH estime, avec bandeau
d'etat. Ce script etait cite dans le compte rendu du Jalon 3 mais absent de
l'archive livree ; il est retabli ici sans modification de schema.

Usage :
    python scripts/dashboard_matplotlib.py [--db fog/data/fog_battery.db]
                                           [--out dashboard.png]
"""

from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def load_telemetrie(db_path: str) -> pd.DataFrame:
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query(
        "SELECT seq, ts, t_ms, v, i_ma, t_c, q_mah, etat FROM telemetrie ORDER BY id",
        conn,
    )
    conn.close()
    return df


def load_soh(db_path: str) -> pd.DataFrame:
    conn = sqlite3.connect(db_path)
    try:
        df = pd.read_sql_query(
            "SELECT ts, source, scenario, soh_pct, methode FROM resultats_soh ORDER BY id",
            conn,
        )
    except sqlite3.OperationalError:
        df = pd.DataFrame()
    conn.close()
    return df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.getenv("FOG_DB_PATH", "fog/data/fog_battery.db"))
    ap.add_argument("--out", default="dashboard_wp5.png")
    args = ap.parse_args()

    if not Path(args.db).exists():
        raise SystemExit(f"Base introuvable : {args.db} (lancer d'abord la pile Fog)")

    df = load_telemetrie(args.db)
    if df.empty:
        raise SystemExit("Aucune telemetrie dans la base.")

    soh_df = load_soh(args.db)
    dernier_etat = df["etat"].iloc[-1] if "etat" in df else "inconnu"
    soh_val = soh_df["soh_pct"].iloc[-1] if not soh_df.empty else None

    fig, axes = plt.subplots(4, 1, figsize=(11, 9), sharex=True)
    t = df["t_ms"] / 1000.0

    axes[0].plot(t, df["v"], color="tab:blue")
    axes[0].set_ylabel("Tension (V)"); axes[0].grid(alpha=0.3)
    axes[1].plot(t, df["i_ma"], color="tab:orange")
    axes[1].set_ylabel("Courant (mA)"); axes[1].grid(alpha=0.3)
    axes[2].plot(t, df["t_c"], color="tab:red")
    axes[2].set_ylabel("Temperature (C)"); axes[2].grid(alpha=0.3)
    axes[3].plot(t, df["q_mah"], color="tab:green")
    axes[3].set_ylabel("Q (mAh)"); axes[3].set_xlabel("Temps (s)"); axes[3].grid(alpha=0.3)

    titre = f"Banc Battery Meter - equipe 09 | etat: {dernier_etat}"
    if soh_val is not None:
        titre += f" | SoH estime: {soh_val:.2f} %"
    fig.suptitle(titre)
    fig.tight_layout()
    fig.savefig(args.out, dpi=130)
    print(f"Dashboard ecrit : {args.out} ({len(df)} echantillons)")


if __name__ == "__main__":
    main()
