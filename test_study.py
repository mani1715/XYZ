from pathlib import Path
import numpy as np
import pandas as pd
import joblib
import pytest
from dataset import X, dev, test, g, y
from rules import review
from study import calibrate, decision, partitions, work, pipeline
from sus import score, summarize


def test_boundaries():
    for p, band, flag in [
        ([0.76, 0.24, 0], "Low", False),
        ([0.5, 0.5, 0], "Intermediate", True),
        ([0.25, 0, 0.75], "High", False),
        ([0, 0, 1], "High", False),
    ]:
        r = review(np.array(p), "cat")
        assert r["band"] == band and r["uncertain"] == flag and r["recommendation"]


def test_nested_partitions():
    assert not set(g[dev]) & set(g[test])
    for a, b in partitions(dev, 129):
        seen = []
        for train, val in partitions(a, 73):
            assert not set(g[train]) & set(g[val])
            assert not set(g[b]) & set(g[train]) and not set(g[b]) & set(g[val])
            seen.extend(val)
        assert sorted(seen) == sorted(a)


def test_training_pipeline():
    a, b = next(partitions(dev, 42))
    model = pipeline("Borderline", "MI").fit(X.iloc[a], y[a])
    np.testing.assert_allclose(model.named_steps["scale"].mean_, X.iloc[a].mean())
    assert model.named_steps["model"].n_features_in_ == 12
    preds = model.predict_proba(X.iloc[b])
    assert preds.shape == (len(b), 3)
    np.testing.assert_allclose(preds.sum(1), 1)


def test_calibration_artifacts():
    raw = pd.read_csv(work / "Raw.csv")
    cols = ["normal", "suspect", "pathological"]
    for kind in ["Platt", "Isotonic"]:
        p = calibrate(raw[cols].values, joblib.load(work / (kind + ".joblib")))
        np.testing.assert_allclose(p.sum(1), 1)
        np.testing.assert_allclose(p, pd.read_csv(work / (kind + ".csv"))[cols], atol=1e-7)
    assert decision(np.array([[0.65, 0.2, 0.15], [0.7, 0.2, 0.10]]), 0.15).tolist() == [2, 0]


def test_sus(tmp_path):
    assert score([5, 1] * 5) == 100 and score([1, 5] * 5) == 0 and score([3] * 10) == 50
    for values in [[0] * 10, [6] * 10, [3] * 9, [False] * 10]:
        with pytest.raises(ValueError):
            score(values)
    empty = Path("SUS-template.csv")
    assert summarize(empty)["mean"] is None
    file = tmp_path / "answers.csv"
    file.write_bytes(empty.read_bytes() + b"5,1,5,1,5,1,5,1,5,1\n3,3,3,3,3,3,3,3,3,3\n")
    assert summarize(file)["mean"] == 75
