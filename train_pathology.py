"""Select a binary Pathological review flag on recording-grouped development folds."""

import hashlib
import json

import joblib
import numpy as np
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.model_selection import StratifiedGroupKFold
from xgboost import XGBClassifier

from dataset import X, y, dev, g, out

SEEDS = [42, 129, 317]
TARGET = 0.95
FOLDS = 5


def candidates():
    trees = dict(n_estimators=200, n_jobs=1, random_state=42, class_weight="balanced")
    return {
        "Random forest": RandomForestClassifier(**trees),
        "Extra trees": ExtraTreesClassifier(**trees),
        "CatBoost": CatBoostClassifier(
            depth=5, iterations=140, learning_rate=0.09, auto_class_weights="Balanced",
            random_seed=42, thread_count=2, verbose=False, allow_writing_files=False,
        ),
        "LightGBM": LGBMClassifier(
            num_leaves=12, n_estimators=90, learning_rate=0.08, class_weight="balanced",
            n_jobs=2, random_state=42, verbosity=-1,
        ),
        "XGBoost": XGBClassifier(
            max_depth=4, n_estimators=100, learning_rate=0.09, scale_pos_weight=5,
            n_jobs=2, random_state=42,
        ),
    }


def choose_cutoff(truth, scores):
    """Maximize pooled precision subject to minimum recall in each repeat."""
    positives = np.sort(scores[:, truth], axis=1)
    negatives = np.sort(scores[:, ~truth], axis=1)
    grid = np.arange(1, 10001) / 10000
    caught = np.array([len(row) - row.searchsorted(grid) for row in positives])
    extra = np.array([len(row) - row.searchsorted(grid) for row in negatives])
    recall = caught / truth.sum()
    precision = caught.sum(0) / np.maximum(1, (caught + extra).sum(0))
    eligible = np.flatnonzero(recall.min(0) >= TARGET)
    if not len(eligible):
        return None
    j = max(eligible, key=lambda k: (precision[k], recall[:, k].mean(), grid[k]))
    return dict(cutoff=float(grid[j]), precision=float(precision[j]), recall=recall[:, j].tolist())


def train():
    features = X.iloc[dev]
    truth = y[dev] == 2
    groups = g[dev]
    choices = {}
    for name, estimator in candidates().items():
        scores = np.full((len(SEEDS), len(dev)), np.nan)
        for i, seed in enumerate(SEEDS):
            splitter = StratifiedGroupKFold(FOLDS, shuffle=True, random_state=seed)
            for a, b in splitter.split(features, y[dev], groups):
                assert set(groups[a]).isdisjoint(groups[b])
                assert np.isnan(scores[i, b]).all()
                estimator.fit(features.iloc[a], truth[a].astype(int))
                scores[i, b] = estimator.predict_proba(features.iloc[b])[:, 1]
        assert np.isfinite(scores).all()
        choice = choose_cutoff(truth, scores)
        print(name, choice, flush=True)
        if choice:
            choices[name] = choice
    if not choices:
        raise RuntimeError("No candidate met the development recall target.")
    best = max(choices, key=lambda k: (choices[k]["precision"], np.mean(choices[k]["recall"])))
    model = candidates()[best].fit(features, truth.astype(int))
    path = out / "pathology.joblib"
    joblib.dump(model, path, compress=3)
    record = dict(
        model=best, cutoff=choices[best]["cutoff"], target=TARGET, seeds=SEEDS, folds=FOLDS,
        development=len(dev), positives=int(truth.sum()), features=list(features), candidates=choices,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )
    (out / "pathology.json").write_text(json.dumps(record, indent=2) + "\n")
    print("Selected", best, record["cutoff"], flush=True)


if __name__ == "__main__":
    train()
