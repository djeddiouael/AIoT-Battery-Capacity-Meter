"""Tests unitaires du service Fog : extraction de features et validation."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fog" / "fog_service"))

from fog_service import extract_features_canoniques  # noqa: E402

CANONICAL = {
    "v_debut": 4.15,
    "v_fin": 4.00,
    "pente_mv_min": -18.5,
    "i_moy_ma": 500.0,
    "t_max_c": 26.0,
}


def test_canonical():
    feats = extract_features_canoniques(CANONICAL)
    assert feats == [4.15, 4.00, -18.5, 500.0, 26.0]


def test_legacy_i_moy_amperes():
    p = dict(CANONICAL)
    del p["i_moy_ma"], p["t_max_c"]
    p["i_moy"] = 0.5
    p["t_max"] = 26.0
    feats = extract_features_canoniques(p)
    assert feats is not None and feats[3] == 500.0 and feats[4] == 26.0


def test_missing_returns_none():
    p = dict(CANONICAL)
    del p["pente_mv_min"]
    assert extract_features_canoniques(p) is None


def test_implausible_returns_none():
    p = dict(CANONICAL, i_moy_ma=99999.0)
    assert extract_features_canoniques(p) is None
