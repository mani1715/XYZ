"""Secondary review signal. Never consumes CTG identifiers, reference labels or outcomes."""

import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from explain import index_explanation

ROOT = Path(__file__).parent / "artifacts"
SPEC = json.loads((ROOT / "pathology.json").read_text())
MODEL = ROOT / "pathology.joblib"
if hashlib.sha256(MODEL.read_bytes()).hexdigest() != SPEC["sha256"]:
    raise ValueError("Pathological review model does not match its development cutoff")
estimator = joblib.load(MODEL)
if list(estimator.classes_) != [0, 1] or not 0 < SPEC["cutoff"] <= 1:
    raise ValueError("Invalid Pathological review model or cutoff")


def scores(batch):
    frame = pd.DataFrame(np.asarray(batch), columns=SPEC["features"])
    return estimator.predict_proba(frame)[:, 1]


def decision(prediction, score):
    return dict(
        pathologyScore=float(score),
        pathologyReview=bool(prediction == 2 or score >= SPEC["cutoff"]),
    )


def explain_review(values, reference):
    # Same grouped estimator as the index, on a separate scalar output.
    indices = np.random.default_rng(42).choice(len(reference), size=128, replace=False)
    return index_explanation(values, reference[indices], lambda rows: 100 * scores(rows))
