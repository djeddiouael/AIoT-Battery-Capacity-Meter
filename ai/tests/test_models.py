"""Tests modeles WP6.2 : chargement, prediction, ordre des features, int8."""

import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ai" / "src"))
from features.schema import FEATURE_NAMES  # noqa: E402

MLP = ROOT / "ai/models/advanced/model_mlp.joblib"
RF = ROOT / "ai/models/baseline/model_rf.joblib"
NPZ = ROOT / "ai/models/quantized/model_mlp_int8.npz"


@pytest.fixture(scope="module")
def sample():
    df = pd.read_csv(ROOT / "ai/dataset/splits/test.csv").head(20)
    return df[FEATURE_NAMES].to_numpy(), df["soh_pct"].to_numpy()


def test_models_exist():
    assert MLP.exists() and RF.exists() and NPZ.exists()


def test_mlp_pipeline_predict(sample):
    X, _ = sample
    pipe = joblib.load(MLP)
    pred = pipe.predict(X)
    assert pred.shape == (len(X),)
    assert np.all((pred >= 0) & (pred <= 105))


def test_rf_predict(sample):
    X, _ = sample
    rf = joblib.load(RF)
    pred = rf.predict(X)
    assert pred.shape == (len(X),)


def test_feature_order_contract(sample):
    """Le pipeline attend exactement FEATURE_NAMES dans l'ordre canonique."""
    X, y = sample
    pipe = joblib.load(MLP)
    pred_correct = pipe.predict(X)
    # permutation volontaire -> la prediction doit changer (ordre contractuel)
    X_perm = X[:, [1, 0, 2, 3, 4]]
    pred_perm = pipe.predict(X_perm)
    assert not np.allclose(pred_correct, pred_perm)


def test_deployed_models_identical():
    """fog/models et cloud/models doivent contenir le meme MLP que advanced/."""
    import hashlib

    def h(p):
        return hashlib.md5(Path(p).read_bytes()).hexdigest()

    assert h(ROOT / "ai/models/advanced/model_mlp.joblib") == h(ROOT / "fog/models/model_fog.joblib")
    assert h(ROOT / "ai/models/advanced/model_mlp.joblib") == h(ROOT / "cloud/models/model_cloud.joblib")


def test_int8_npz_consistency(sample):
    """Le npz int8 doit reproduire le pipeline a ~0.1 pres."""
    z = np.load(NPZ)
    X, _ = sample
    mean, scale = z["scaler_mean"], z["scaler_scale"]
    h = ((X - mean) / scale).astype(np.float32)
    for i in range(3):
        w = z[f"layer{i}_w_q"].astype(np.float32) * float(z[f"layer{i}_scale"])
        b = z[f"layer{i}_b"].astype(np.float32)
        h = h @ w + b
        if i < 2:
            h = np.maximum(h, 0)
    pred_q = np.clip(h[:, 0], 0, 105)
    pipe = joblib.load(MLP)
    pred_ref = pipe.predict(X)
    assert np.max(np.abs(pred_q - pred_ref)) < 0.5
