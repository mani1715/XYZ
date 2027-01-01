"""Comparable M3 baselines, release checksums, development plots and reviewer packets."""

import re, json, hashlib
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.base import clone
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
from study import partitions, work, metrics
from dataset import CTG_PATH, X, y, g, dev, test, out
from publish_study import publish
from rules import MODELS, VERSION


def baselines():
    report = json.loads((out / "report.json").read_text())
    models = {
        "Logistic regression": LogisticRegression(max_iter=1500, class_weight="balanced"),
        "KNN": KNeighborsClassifier(),
        "SVM": SVC(class_weight="balanced"),
        "Decision tree": DecisionTreeClassifier(random_state=42),
        "Gaussian NB": GaussianNB(),
        "Random forest": RandomForestClassifier(random_state=42),
        "Extra trees": ExtraTreesClassifier(random_state=42),
    }
    rows = []
    for name, estimator in models.items():
        for seed in [129, 317, "holdout"]:
            for i, (a, b) in enumerate([(dev, test)] if seed == "holdout" else partitions(dev, seed)):
                pipe = make_pipeline(StandardScaler(), clone(estimator)).fit(X.iloc[a], y[a])
                q = pipe.predict(X.iloc[b])
                if name == "SVM":
                    # Use decision margins directly for OvR AUC. No internal random CV for SVM probabilities.
                    margins = pipe.decision_function(X.iloc[b])
                    stats = metrics(y[b], np.eye(3)[q], q)
                    stats.update(auc=roc_auc_score(np.eye(3)[y[b]], margins), brier=None, loss=None)
                else:
                    stats = metrics(y[b], pipe.predict_proba(X.iloc[b]), q)
                if seed == "holdout":
                    assert np.isclose(stats["macro"], report["results"][name]["macro"])
                rows.append(dict(model=name, seed=seed, fold=i, **stats))
    df = pd.DataFrame(rows)
    df.to_csv(work / "baselines.csv", index=False)
    history = pd.concat([df[df.seed != "holdout"], pd.read_csv(out / "folds.csv")])
    cv = history.groupby("model")[["macro", "balanced", "pathological", "accuracy", "auc"]].agg(
        ["mean", "std"]
    )
    cv.columns = ["_".join(c) for c in cv]
    cv.sort_values("macro_mean", ascending=False).to_csv(work / "comparison.csv")


def plots():
    plt.rcParams.update({"text.color": "#19233e", "axes.spines.right": False, "axes.spines.top": False})
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), layout="constrained")
    df = pd.read_csv(work / "ablation.csv")
    means = df[df.fold != "holdout"].groupby("variant").macro.agg(["mean", "std"]).sort_values("mean")
    axes[0].barh(
        means.index, means["mean"], xerr=means["std"], color="#5544cf", ecolor="#161d34", capsize=3
    )
    axes[0].set(
        xlim=(0, 1),
        xlabel="Macro-F1  /  mean ± sample SD",
        title="Development  ·  three outer recording folds",
    )
    a = axes[1]
    a.plot([0, 1], [0, 1], "--", color="#98a3b7")
    for method, color in zip(["Raw", "Platt", "Isotonic"], ["#5946db", "#087960", "#ce4461"]):
        data = pd.read_csv(work / (method + ".csv"))
        obs, pred = calibration_curve(data.truth == 2, data.pathological, n_bins=8)
        a.plot(pred, obs, "o-", color=color, label=method)
    a.set(
        xlim=(-0.03, 1.03),
        ylim=(-0.03, 1.03),
        xlabel="Mean predicted probability",
        ylabel="Observed fraction",
        title="Holdout  ·  Pathological label reliability",
    )
    a.legend(frameon=False)
    fig.savefig(work / "validation.png", dpi=165)
    plt.close(fig)


def packets():
    import app

    descriptions = re.findall(
        r"  '([^']+)',",
        Path("src/features.ts")
        .read_text(encoding="utf-8")
        .split("export const descriptions = [")[1]
        .split("]")[0],
    )
    df = X.iloc[dev].describe().T
    df.insert(0, "meaning", descriptions)
    df.index.name = "code"
    df.to_csv(work / "dictionary.csv")
    sets = {}
    for label, ids in [("development", dev), ("evaluation", test)]:
        sets[label] = dict(rows=len(ids), files=len(set(g[ids])), classes=np.bincount(y[ids]).tolist())
    pd.concat([X.iloc[dev].describe().T, X.iloc[test].describe().T], keys=sets).to_csv(
        work / "cohorts.csv"
    )
    names = [
        CTG_PATH.as_posix(),
        "artifacts/pathology.json",
        "artifacts/pathology.joblib",
        "artifacts/study/pathology-audit.json",
        "pathology.py",
        "train_pathology.py",
        "audit_pathology.py",
        "artifacts/model.cbm",
        "artifacts/stack.joblib",
        "artifacts/report.json",
        "artifacts/validation.json",
        "artifacts/experiments.json",
        "artifacts/reference.csv",
        "artifacts/examples.csv",
        "rules.json",
        "rules.py",
        "app.py",
        "access.py",
        "report_pdf.py",
        "ensemble.py",
        "explain.py",
        "study.py",
        "artifacts/study/training-pipeline.joblib",
    ]
    manifest = dict(
        models=MODELS,
        rules=VERSION,
        partitions=sets,
        sha256={k: hashlib.sha256(Path(k).read_bytes()).hexdigest() for k in names},
    )
    (work / "manifest.json").write_text(json.dumps(manifest, indent=2))
    records = pd.read_csv(out / "examples.csv")
    cases = pd.concat(
        [
            records[(records.label == 2) & (records.prediction != 2)],
            records.nsmallest(4, "confidence"),
            records[records.label == records.prediction].groupby("label").head(1),
        ]
    ).drop_duplicates("source")
    rows = []
    for i, s in enumerate(cases.source):
        key = f"CTG-{s:04}"
        example = app.examples[key]
        for mode in [False, True]:
            r = app.predict(example["values"], use_stack=mode)
            top = np.argsort(-np.abs(r["effects"]))[:3]
            lime = sorted(r.get("lime", []), key=lambda e: -abs(e["weight"]))[:3]
            rows.append(
                dict(
                    case=key,
                    model=r["modelVersion"],
                    reference=app.labels[example["label"]],
                    predicted=app.labels[r["prediction"]],
                    confidence=r["confidence"],
                    shap=" ".join(f"{app.keys[j]} {r['effects'][j]:+.3f}" for j in top),
                    lime=" ".join(app.keys[e["index"]] for e in lime),
                    r2=r.get("fidelity"),
                    overlap=len(set(top) & {e["index"] for e in lime}) if mode else None,
                    review_prompt=r["recommendation"],
                    plausibility="",
                    concerns="",
                    revision="",
                    reviewer_code="",
                    date="",
                )
            )
            if not i:
                stream = app.render(dict(r, label=example["label"]), app.names, app.keys, app.labels, key, None)
                (out / ("stack-report.pdf" if mode else "sample.pdf")).write_bytes(stream.read())
    pd.DataFrame(rows).to_csv(work / "review-cases.csv", index=False)


if __name__ == "__main__":
    baselines()
    plots()
    publish()
    packets()
