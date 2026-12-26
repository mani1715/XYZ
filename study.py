"""Additional development studies. Does not select a replacement production model."""

import os

os.environ.setdefault("OMP_NUM_THREADS", "2")
import json, joblib, optuna
from functools import partial
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier, Pool
from lightgbm import LGBMClassifier
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import RFE, SelectKBest, mutual_info_classif
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.metrics import (
    f1_score,
    recall_score,
    accuracy_score,
    balanced_accuracy_score,
    roc_auc_score,
    precision_score,
    matthews_corrcoef,
    confusion_matrix,
    log_loss,
)
from imblearn.over_sampling import SMOTE, BorderlineSMOTE, ADASYN
from imblearn.combine import SMOTETomek
from imblearn.pipeline import Pipeline
from dataset import X, y, g, dev, test, out, x, d, idx
from ensemble import folds

work = out / "study"
work.mkdir(exist_ok=True)
seed = 42
optuna.logging.set_verbosity(optuna.logging.WARNING)


def metrics(t, p, q=None):
    if q is None:
        q = p.argmax(1)
    return dict(
        accuracy=accuracy_score(t, q),
        balanced=balanced_accuracy_score(t, q),
        macro=f1_score(t, q, average="macro"),
        weighted=f1_score(t, q, average="weighted"),
        precision_macro=precision_score(t, q, average="macro", zero_division=0),
        precision_weighted=precision_score(t, q, average="weighted", zero_division=0),
        recall_weighted=recall_score(t, q, average="weighted"),
        mcc=matthews_corrcoef(t, q),
        auc=roc_auc_score(t, p, multi_class="ovr"),
        loss=log_loss(t, p),
        brier=np.square(p - np.eye(3)[t]).sum(1).mean(),
        **dict(zip(["normal", "suspect", "pathological"], recall_score(t, q, average=None))),
        matrix=json.dumps(confusion_matrix(t, q).tolist()),
    )


def cat():
    return CatBoostClassifier(
        verbose=False,
        iterations=110,
        depth=5,
        learning_rate=0.15,
        random_seed=seed,
        thread_count=2,
        allow_writing_files=False,
    )


class ShapSelector(TransformerMixin, BaseEstimator):
    def fit(self, X, y):
        m = cat().fit(X, y)
        values = m.get_feature_importance(Pool(X, y), type="ShapValues", thread_count=2)
        self.indices_ = np.abs(values[:, :, :-1]).mean((0, 1)).argsort()[-12:]
        return self

    def transform(self, X):
        return X[:, self.indices_]


def pipeline(sample="None", select="None", robust=False, weighted=False, tree=False):
    samplers = {
        "SMOTE": SMOTE,
        "Borderline": BorderlineSMOTE,
        "ADASYN": ADASYN,
        "SMOTE-Tomek": SMOTETomek,
    }
    selectors = {
        "MI": SelectKBest(partial(mutual_info_classif, random_state=seed), k=12),
        "RFE": RFE(LogisticRegression(max_iter=1200), n_features_to_select=12, step=3),
        "SHAP": ShapSelector(),
    }
    m = (
        DecisionTreeClassifier(random_state=seed)
        if tree
        else RandomForestClassifier(
            n_estimators=100, random_state=seed, class_weight="balanced" if weighted else None, n_jobs=2
        )
    )
    return Pipeline(
        [
            ("scale", RobustScaler() if robust else StandardScaler()),
            ("select", selectors.get(select, "passthrough")),
            ("resample", samplers[sample](random_state=seed) if sample != "None" else "passthrough"),
            ("model", m),
        ]
    )


def partitions(ids, random_state):
    for a, b in folds(y[ids], g[ids], random_state):
        yield ids[a], ids[b]


def screening():
    rows = []
    variants = [(s, {"sample": s}) for s in ["None", "SMOTE", "Borderline", "ADASYN", "SMOTE-Tomek"]]
    variants += [("Robust", dict(robust=True)), ("Weighted", dict(weighted=True))]
    variants += [(k, dict(select=k)) for k in ["MI", "RFE", "SHAP"]]
    for k, kwargs in variants:
        for i, (a, b) in enumerate(partitions(dev, 42)):
            m = pipeline(**kwargs).fit(X.iloc[a], y[a])
            sel = m.named_steps["select"]
            pos = (
                sel.indices_
                if k == "SHAP"
                else sel.get_support(indices=True) if k in ["MI", "RFE"] else np.arange(21)
            )
            rows.append(
                dict(
                    setting=k,
                    fold=i,
                    features=" ".join(X.columns[pos]),
                    **metrics(y[b], m.predict_proba(X.iloc[b])),
                )
            )
        print("Completed", k, flush=True)
    pd.DataFrame(rows).to_csv(work / "preprocessing.csv", index=False)
    joblib.dump(
        pipeline("SMOTE").fit(X.iloc[dev], y[dev]), work / "training-pipeline.joblib", compress=3
    )


def reproduce():
    # Separate row-wise approximation of the LightGBM experiment, without histogram Mean.
    features = x.drop(columns="Mean").round(3)
    target = d.NSP.to_numpy(int) - 1
    rows = []
    cases = [train_test_split(np.arange(len(x)), test_size=0.2, random_state=42, stratify=target)]
    cases += list(StratifiedKFold(5, shuffle=True, random_state=42).split(features, target))
    for j, (a, b) in enumerate(cases):
        for sm in [False, True]:
            train, labels = features.iloc[a], target[a]
            if sm:
                train, labels = SMOTE(random_state=42).fit_resample(train, labels)
            p = (
                LGBMClassifier(verbosity=-1, n_jobs=2, random_state=42)
                .fit(train, labels)
                .predict_proba(features.iloc[b])
            )
            rows.append(
                dict(split="80/20" if not j else "CV", fold=j, smote=sm, **metrics(target[b], p))
            )
    pd.DataFrame(rows).to_csv(work / "paper.csv", index=False)


def bases(a, b, smote):
    return np.array(
        [
            m.fit(X.iloc[a], y[a]).predict_proba(X.iloc[b])
            for m in [
                cat(),
                pipeline("SMOTE" if smote else "None"),
                LGBMClassifier(
                    n_estimators=80,
                    num_leaves=12,
                    learning_rate=0.08,
                    verbosity=-1,
                    n_jobs=2,
                    random_state=42,
                ),
            ]
        ]
    )


def fit_calibrator(p, t, kind):
    if kind == "Raw":
        return None
    return [
        (
            IsotonicRegression(out_of_bounds="clip").fit(p[:, i], t == i)
            if kind == "Isotonic"
            else LogisticRegression(C=1e3).fit(p[:, [i]], t == i)
        )
        for i in range(3)
    ]


def calibrate(p, models):
    if not models:
        return p
    values = np.column_stack(
        [
            m.predict(p[:, i]) if isinstance(m, IsotonicRegression) else m.predict_proba(p[:, [i]])[:, 1]
            for i, m in enumerate(models)
        ]
    )
    values = np.clip(values, 1e-7, 1)
    return values / values.sum(1, keepdims=True)


def decision(p, threshold):
    return np.where(p[:, 2] >= threshold, 2, p[:, :2].argmax(1))


def experiment(a, b, fold_id):
    # Tuning, calibration fitting and threshold selection use only group OOF predictions from a.
    assert not set(g[a]) & set(g[b])
    z = np.zeros((3, len(y), 3))
    for train, val in partitions(a, 73):
        z[:, val, :] = bases(train, val, True)

    def objective(trial):
        w = [trial.suggest_float(k, 0.05, 1.0) for k in ["cat", "forest", "light"]]
        return f1_score(y[a], np.average(z[:, a, :], 0, w).argmax(1), average="macro")

    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=42))
    study.optimize(objective, n_trials=40)
    study.trials_dataframe().to_csv(work / f"weights-{fold_id}.csv", index=False)
    w = list(study.best_params.values())
    oof = np.average(z[:, a, :], 0, w)
    held = bases(a, b, True)
    raw = np.average(held, 0, w)
    no_sample = held.copy()
    no_sample[1] = pipeline().fit(X.iloc[a], y[a]).predict_proba(X.iloc[b])
    tests = {
        "Tuned vote": raw,
        "No resampling": np.average(no_sample, 0, w),
        "No tuning": held.mean(0),
        "Single tree": pipeline("SMOTE", tree=True).fit(X.iloc[a], y[a]).predict_proba(X.iloc[b]),
        "Forest only": held[1],
        "CatBoost only": held[0],
        "LightGBM only": held[2],
    }
    results = [dict(fold=fold_id, variant=k, **metrics(y[b], v)) for k, v in tests.items()]
    thresholds = []
    for kind in ["Raw", "Platt", "Isotonic"]:
        fitted = fit_calibrator(oof, y[a], kind)
        train = calibrate(oof, fitted)
        p = calibrate(raw, fitted)
        options = []
        for cutoff in np.arange(5, 96, 5) / 100:
            q = decision(train, cutoff)
            recall = recall_score(y[a], q, average=None)[2]
            macro = f1_score(y[a], q, average="macro")
            options.append((recall >= 0.9, macro if recall >= 0.9 else recall, macro, cutoff))
            thresholds.append(
                dict(fold=fold_id, method=kind, threshold=cutoff, recall=recall, macro=macro)
            )
        threshold = max(options)[-1]
        if kind != "Raw":
            results.append(dict(fold=fold_id, variant=kind, **metrics(y[b], p)))
        results.append(
            dict(
                fold=fold_id,
                variant=kind + " threshold",
                threshold=threshold,
                **metrics(y[b], p, decision(p, threshold)),
            )
        )
        if fold_id == "holdout":
            pd.DataFrame(
                dict(
                    row=idx[b] + 1,
                    truth=y[b],
                    normal=p[:, 0],
                    suspect=p[:, 1],
                    pathological=p[:, 2],
                    decision=decision(p, threshold),
                )
            ).to_csv(work / f"{kind}.csv", index=False)
            if fitted:
                joblib.dump(fitted, work / f"{kind}.joblib")
    return results, thresholds


if __name__ == "__main__":
    reproduce()
    screening()
    results, thresholds = [], []
    for k, (a, b) in enumerate([*partitions(dev, 129), (dev, test)]):
        print("Nested experiment", k, flush=True)
        r, t = experiment(a, b, "holdout" if k == 3 else k + 1)
        results.extend(r)
        thresholds.extend(t)
        pd.DataFrame(results).to_csv(work / "ablation.csv", index=False)
        pd.DataFrame(thresholds).to_csv(work / "thresholds.csv", index=False)
