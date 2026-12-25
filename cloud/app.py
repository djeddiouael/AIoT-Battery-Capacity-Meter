import json
import os
import sqlite3
import time
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

app = FastAPI(title="Equipe 09 - Battery Capacity Meter Cloud API", version="1.0.0")

DB_PATH = os.getenv(
    "CLOUD_DB_PATH",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloud_battery.db"),
)
MODELS_DIR = os.getenv(
    "MODELS_DIR",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "models"),
)
MODEL_CLOUD_PATH = os.path.join(MODELS_DIR, "model_cloud.joblib")

cloud_model = None


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    os.makedirs(MODELS_DIR, exist_ok=True)
    conn = get_conn()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS mesures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seq INTEGER,
            ts INTEGER,
            t_ms INTEGER,
            v REAL,
            i_ma REAL,
            t_c REAL,
            q_mah REAL,
            etat TEXT,
            received_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS inferences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts INTEGER,
            v_debut REAL,
            v_fin REAL,
            pente_mv_min REAL,
            i_moy_ma REAL,
            t_max_c REAL,
            soh_pct REAL,
            methode TEXT,
            raw_json TEXT,
            received_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()
    conn.close()


@app.on_event("startup")
def on_startup():
    global cloud_model
    init_db()
    if os.path.exists(MODEL_CLOUD_PATH):
        try:
            import joblib

            cloud_model = joblib.load(MODEL_CLOUD_PATH)
        except Exception:
            cloud_model = None


class LotMesures(BaseModel):
    mesures: list[dict[str, Any]]


@app.get("/health")
def health():
    return {"status": "ok", "service": "cloud-api", "model_loaded": cloud_model is not None}


@app.post("/api/v1/mesures")
def recevoir_mesures(lot: LotMesures):
    conn = get_conn()
    rows = [
        (
            m.get("seq"),
            m.get("ts"),
            m.get("t_ms"),
            m.get("v"),
            m.get("i_ma"),
            m.get("t_c"),
            m.get("q_mah"),
            m.get("etat"),
        )
        for m in lot.mesures
    ]
    conn.executemany(
        "INSERT INTO mesures (seq, ts, t_ms, v, i_ma, t_c, q_mah, etat) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    conn.close()
    return {"ok": True, "inserted": len(rows)}


def extract_features_canoniques(fenetre: dict) -> list[float] | None:
    """Contrat WP6 : v_debut, v_fin, pente_mv_min, i_moy_ma, t_max_c.

    Retro-compatible avec les cles legacy du firmware Jalon 2 :
    i_moy (A -> mA) et t_max (degC). Retourne None si invalide.
    """
    try:
        i_moy_ma = fenetre.get("i_moy_ma")
        if i_moy_ma is None and fenetre.get("i_moy") is not None:
            i_moy_ma = float(fenetre["i_moy"]) * 1000.0
        t_max_c = fenetre.get("t_max_c")
        if t_max_c is None:
            t_max_c = fenetre.get("t_max")
        vals = [
            float(fenetre["v_debut"]),
            float(fenetre["v_fin"]),
            float(fenetre["pente_mv_min"]),
            float(i_moy_ma),
            float(t_max_c),
        ]
    except (KeyError, TypeError, ValueError):
        return None
    if not (2.5 <= vals[0] <= 4.5 and 2.5 <= vals[1] <= 4.5 and 0.0 <= vals[3] <= 2000.0):
        return None
    return vals


@app.post("/api/v1/inference")
def inferer_soh(fenetre: dict[str, Any]):
    features = extract_features_canoniques(fenetre)
    if features is None:
        raise HTTPException(
            status_code=422,
            detail="Features invalides : requis v_debut, v_fin, pente_mv_min, "
            "i_moy_ma (ou i_moy en A), t_max_c (ou t_max)",
        )
    v_debut, v_fin, pente, i_moy, t_max = features

    if cloud_model is not None:
        soh_pct = float(cloud_model.predict([features])[0])
        methode = "cloud_ml"
    else:
        # Fallback heuristique si le modele WP6 est absent
        chute = max(0.0, v_debut - v_fin)
        soh_pct = max(0.0, min(100.0, 100.0 - chute * 45.0))
        methode = "cloud_heuristique_sans_modele"

    soh_pct = round(max(0.0, min(100.0, soh_pct)), 2)
    etat_cellule = "saine" if soh_pct >= 80 else ("degradee" if soh_pct >= 50 else "morte")
    ts = int(fenetre.get("ts", time.time()))

    conn = get_conn()
    conn.execute(
        """
        INSERT INTO inferences (ts, v_debut, v_fin, pente_mv_min, i_moy_ma, t_max_c, soh_pct, methode, raw_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (ts, v_debut, v_fin, pente, i_moy, t_max, soh_pct, methode, json.dumps(fenetre)),
    )
    conn.commit()
    conn.close()

    return {
        "ts": ts,
        "soh_pct": soh_pct,
        "scenario": "S1",
        "methode": methode,
        "etat_cellule": etat_cellule,
    }


@app.get("/api/v1/modeles")
def lister_modeles():
    """Liste les modeles disponibles dans MODELS_DIR (versionnement WP6)."""
    if not os.path.isdir(MODELS_DIR):
        return {"modeles": []}
    fichiers = sorted(f for f in os.listdir(MODELS_DIR) if f.endswith(".joblib"))
    return {"modeles": fichiers, "default": "model_cloud.joblib"}


@app.get("/api/v1/modeles/{version}")
def telecharger_modele(version: str):
    """Telecharge un modele par nom ou alias.

    - "latest" ou "cloud" -> model_cloud.joblib (modele actif du Cloud, S1)
    - "fog" -> model_fog.joblib (modele destine au Fog, S2)
    - tout autre nom -> fichier <version> dans MODELS_DIR s'il existe,
      ou model_<version>.joblib (compatibilite avec l'ancienne convention).
    """
    alias = {
        "latest": "model_cloud.joblib",
        "cloud": "model_cloud.joblib",
        "fog": "model_fog.joblib",
    }
    filename = alias.get(version)
    if filename is None:
        filename = version if version.endswith(".joblib") else f"model_{version}.joblib"
        if not os.path.exists(os.path.join(MODELS_DIR, filename)):
            alt = f"{version}.joblib" if not version.endswith(".joblib") else version
            if os.path.exists(os.path.join(MODELS_DIR, alt)):
                filename = alt
    path = os.path.join(MODELS_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail=f"Modele {filename} non disponible")
    return FileResponse(path, filename=filename)


@app.get("/api/v1/tests")
def lister_tests(limit: int = 50):
    conn = get_conn()
    inferences = [dict(r) for r in conn.execute("SELECT * FROM inferences ORDER BY id DESC LIMIT ?", (limit,)).fetchall()]
    total_mesures = conn.execute("SELECT COUNT(*) AS n FROM mesures").fetchone()["n"]
    conn.close()
    return {"total_mesures": total_mesures, "dernieres_inferences": inferences}
