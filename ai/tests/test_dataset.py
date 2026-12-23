"""Tests dataset WP6.1 : chargement, qualite, split anti-fuite."""

import pandas as pd
import pytest

from features.schema import FEATURE_NAMES

DATA = "ai/dataset/splits"


@pytest.fixture(scope="module")
def splits():
    return {n: pd.read_csv(f"{DATA}/{n}.csv") for n in ("train", "val", "test")}


def test_dataset_size(splits):
    total = sum(len(d) for d in splits.values())
    assert total >= 1000, f"dataset trop petit : {total} < 1000"


def test_no_missing_features(splits):
    for name, df in splits.items():
        assert df[FEATURE_NAMES].notna().all().all(), f"NaN dans {name}"


def test_feature_ranges(splits):
    for name, df in splits.items():
        assert (df["v_debut"] > 3.5).all() and (df["v_debut"] < 4.3).all()
        assert (df["v_fin"] > 2.9).all() and (df["v_fin"] < 4.3).all()
        assert (df["i_moy_ma"] > 50).all() and (df["i_moy_ma"] < 1200).all()
        assert (df["t_max_c"] > -10).all() and (df["t_max_c"] < 80).all()
        assert df["soh_pct"].between(1, 105).all()


def test_no_cell_leakage(splits):
    """Aucune cellule ne doit apparaitre dans deux splits (anti-fuite)."""
    sets = {n: set(d["cell_id"]) for n, d in splits.items()}
    assert not (sets["train"] & sets["val"])
    assert not (sets["train"] & sets["test"])
    assert not (sets["val"] & sets["test"])


def test_label_bounds(splits):
    for name, df in splits.items():
        assert df["soh_pct"].min() > 0 and df["soh_pct"].max() <= 105


def test_processed_matches_splits(splits):
    proc = pd.read_csv("ai/dataset/processed/dataset_processed.csv")
    total = sum(len(d) for d in splits.values())
    assert len(proc) == total
