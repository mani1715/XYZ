"""Publish numeric summaries to the doctor workspace, excluding individual predictions."""

import json
import shutil
from pathlib import Path
import pandas as pd


def publish():
    root = Path("artifacts")
    study = root / "study"
    frame = pd.read_csv(study / "ablation.csv")
    ablation = frame.loc[
        frame.fold == "holdout", ["variant", "macro", "balanced", "pathological", "threshold", "brier"]
    ]
    preprocess = pd.read_csv(study / "preprocessing.csv", keep_default_na=False)
    preprocess = (
        preprocess.groupby("setting")[["macro", "balanced", "pathological", "brier"]]
        .mean()
        .reset_index()
    )
    preprocess = preprocess.rename(columns={"setting": "variant"}).sort_values("macro", ascending=False)
    summary = dict(
        cv=pd.read_csv(study / "comparison.csv", index_col=0).to_dict("index"),
        ablation=json.loads(ablation.to_json(orient="records")),
        preprocessing=preprocess.to_dict("records"),
    )
    (root / "experiments.json").write_text(json.dumps(summary, indent=2))
    shutil.copyfile(study / "validation.png", "static/experiments.png")


if __name__ == "__main__":
    publish()
