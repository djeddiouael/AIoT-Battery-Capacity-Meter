"""Tests contrat de features : schema canonique + aliases legacy."""

import pytest

from features.schema import FEATURE_NAMES, extract_features, soh_to_etat

CANONICAL = {
    "v_debut": 4.15,
    "v_fin": 4.00,
    "pente_mv_min": -18.5,
    "i_moy_ma": 500.0,
    "t_max_c": 26.0,
}


def test_canonical_order():
    feats = extract_features(CANONICAL)
    assert feats == [4.15, 4.00, -18.5, 500.0, 26.0]
    assert len(FEATURE_NAMES) == 5


def test_legacy_aliases():
    """Firmware Jalon 2 : i_moy en amperes, t_max sans _c."""
    legacy = {
        "v_debut": 4.15,
        "v_fin": 4.00,
        "pente_mv_min": -18.5,
        "i_moy": 0.5,   # A -> 500 mA
        "t_max": 26.0,
    }
    feats = extract_features(legacy)
    assert feats is not None
    assert feats[3] == pytest.approx(500.0)
    assert feats[4] == pytest.approx(26.0)


def test_missing_feature_returns_none():
    bad = dict(CANONICAL)
    del bad["v_fin"]
    assert extract_features(bad) is None


def test_invalid_value_returns_none():
    bad = dict(CANONICAL, i_moy_ma="abc")
    assert extract_features(bad) is None


def test_out_of_range_returns_none():
    bad = dict(CANONICAL, v_debut=9.9)
    assert extract_features(bad) is None


def test_soh_to_etat_thresholds():
    assert soh_to_etat(85.0) == "saine"
    assert soh_to_etat(80.0) == "saine"
    assert soh_to_etat(79.9) == "degradee"
    assert soh_to_etat(50.0) == "degradee"
    assert soh_to_etat(49.9) == "morte"
