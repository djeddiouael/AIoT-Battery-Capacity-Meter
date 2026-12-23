"""Tests API Cloud FastAPI - WP6.4 (TestClient, sans reseau)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "cloud"))

from fastapi.testclient import TestClient  # noqa: E402
import app as cloud_app  # noqa: E402


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    db = tmp_path_factory.mktemp("cloud") / "test.db"
    cloud_app.DB_PATH = str(db)
    cloud_app.MODELS_DIR = str(ROOT / "cloud" / "models")
    cloud_app.MODEL_CLOUD_PATH = str(ROOT / "cloud" / "models" / "model_cloud.joblib")
    cloud_app.cloud_model = None
    with TestClient(cloud_app.app) as c:
        # recharge le modele comme au startup
        import joblib, os

        if os.path.exists(cloud_app.MODEL_CLOUD_PATH):
            cloud_app.cloud_model = joblib.load(cloud_app.MODEL_CLOUD_PATH)
        yield c


FENETRE = {
    "ts": 1797960147,
    "v_debut": 4.15,
    "v_fin": 4.00,
    "pente_mv_min": -18.5,
    "i_moy_ma": 500.0,
    "t_max_c": 26.0,
}


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["model_loaded"] is True


def test_inference_canonical(client):
    r = client.post("/api/v1/inference", json=FENETRE)
    assert r.status_code == 200
    d = r.json()
    assert 0 <= d["soh_pct"] <= 105
    assert d["methode"] == "cloud_ml"
    assert d["scenario"] == "S1"
    assert d["etat_cellule"] in ("saine", "degradee", "morte")


def test_inference_legacy_aliases(client):
    legacy = {k: v for k, v in FENETRE.items() if k not in ("i_moy_ma", "t_max_c")}
    legacy["i_moy"] = 0.5  # A
    legacy["t_max"] = 26.0
    r = client.post("/api/v1/inference", json=legacy)
    assert r.status_code == 200
    assert r.json()["methode"] == "cloud_ml"


def test_inference_invalid_422(client):
    r = client.post("/api/v1/inference", json={"v_debut": 4.1})
    assert r.status_code == 422


def test_inference_out_of_range_422(client):
    bad = dict(FENETRE, v_debut=9.9)
    r = client.post("/api/v1/inference", json=bad)
    assert r.status_code == 422


def test_mesures_batch(client):
    lot = {"mesures": [
        {"seq": 1, "ts": 1, "t_ms": 1000, "v": 4.0, "i_ma": 500.0, "t_c": 26.0, "q_mah": 0.5, "etat": "test"},
        {"seq": 2, "ts": 2, "t_ms": 2000, "v": 3.9, "i_ma": 500.0, "t_c": 26.1, "q_mah": 1.0, "etat": "test"},
    ]}
    r = client.post("/api/v1/mesures", json=lot)
    assert r.status_code == 200 and r.json()["inserted"] == 2


def test_modeles_listing_and_download(client):
    r = client.get("/api/v1/modeles")
    assert r.status_code == 200
    assert "model_cloud.joblib" in r.json()["modeles"]
    r2 = client.get("/api/v1/modeles/latest")
    assert r2.status_code == 200
    assert "joblib" in r2.headers.get("content-disposition", "")
    r3 = client.get("/api/v1/modeles/inexistant")
    assert r3.status_code == 404


def test_tests_endpoint(client):
    r = client.get("/api/v1/tests")
    assert r.status_code == 200
    assert "dernieres_inferences" in r.json()
