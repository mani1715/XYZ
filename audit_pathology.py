"""Evaluate the locked predictor and secondary review rule on the full grouped holdout."""

import argparse
import json
import numpy as np

import app
from dataset import X, dev, g, idx, out, test, y
from rules import MODELS, VERSION


def counts(positive, flagged):
    tp, fp = int((positive & flagged).sum()), int((~positive & flagged).sum())
    fn, tn = int((positive & ~flagged).sum()), int((~positive & ~flagged).sum())
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, recall=tp / (tp + fn),
                precision=tp / (tp + fp) if tp + fp else None, specificity=tn / (tn + fp))


def audit(full=False):
    assert set(g[dev]).isdisjoint(g[test])
    ids = np.array([f"CTG-{i+1:04d}" for i in idx[test]])
    positive = y[test] == 2
    report = dict(rows=len(test), positives=int(positive.sum()), recordings=len(set(g[test])),
                  positiveRecordings=len(set(g[test][positive])), rules=VERSION, models={})
    # Only the 21 measurements are passed to the predictors.
    values = X.iloc[test].to_numpy()
    scores = app.pathology.scores(values)
    for mode, source in [("cat", app.examples), ("stack", app.stack_examples)]:
        p = app.probabilities(values, mode == "stack")
        predictions = p.argmax(1)
        classified = predictions == 2
        flagged = np.array([app.pathology.decision(c, s)["pathologyReview"]
                            for c, s in zip(predictions, scores)])
        assert list(source) == list(ids)
        np.testing.assert_array_equal(predictions, [r["prediction"] for r in source.values()])
        np.testing.assert_array_equal(flagged, [r["pathologyReview"] for r in source.values()])
        report["models"][mode] = dict(
            version=MODELS[mode], prediction=counts(positive, classified), review=counts(positive, flagged),
            additionalHits=ids[positive & ~classified & flagged].tolist(),
            missed=ids[positive & ~flagged].tolist(), falseFlags=ids[~positive & flagged].tolist(),
        )
        print(mode, report["models"][mode], flush=True)
        if full:
            for n, i in enumerate(np.flatnonzero(positive), 1):
                r = app.predict(app.validate(values[i].tolist()), use_stack=mode == "stack")
                np.testing.assert_allclose(r["probabilities"], p[i], atol=1e-6)
                assert r["prediction"] == predictions[i] and r["pathologyReview"] == flagged[i]
                for key, expected in [("indexShap", r["score"]), ("pathologyShap", 100 * scores[i])]:
                    explanation = r[key]
                    total = explanation["base"] + sum(f["points"] for f in explanation["factors"])
                    np.testing.assert_allclose(total, expected, atol=1e-6)
                if n % 10 == 0 or n == int(positive.sum()):
                    print(mode, n, "Pathological cases checked with both SHAP explanations", flush=True)
    (out / "study" / "pathology-audit.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="Also check each Pathological explanation")
    audit(parser.parse_args().full)
