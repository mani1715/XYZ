"""Research review prompts for UCI predictions. No clinical trace classification."""

import hashlib
import json
from pathlib import Path
from bisect import bisect_right

ROOT = Path(__file__).parent
CONFIG = json.loads((ROOT / "rules.json").read_text(encoding="utf-8-sig"))
low, high = CONFIG["cuts"]
if not 0 < low < high < 100 or not 0 < CONFIG["confidence"] <= 1 or len(CONFIG["guidance"]) != 3:
    raise ValueError("Invalid research review configuration")


def fingerprint(*files):
    digest = hashlib.sha256()
    for name in files:
        digest.update(hashlib.sha256((ROOT / name).read_bytes()).digest())
    return digest.hexdigest()


MODELS = {
    "cat": "CatBoost v1 / " + fingerprint("artifacts/model.cbm", "artifacts/report.json")[:12],
    "stack": "Stack v2 / " + fingerprint("artifacts/stack.joblib")[:12],
}
VERSION = CONFIG["version"] + " / " + fingerprint("rules.json", "artifacts/pathology.json")[:8]


def review(p, model):
    score = float(50 * p[1] + 100 * p[2])
    c = int(p.argmax())
    uncertain = bool(p[c] < CONFIG["confidence"])
    return dict(
        score=score,
        band=["Low", "Intermediate", "High"][bisect_right(CONFIG["cuts"], score)],
        uncertain=uncertain,
        ruleVersion=VERSION,
        modelVersion=MODELS[model],
        review="Low confidence - flag for manual review" if uncertain else "Independent review required",
        recommendation=CONFIG["uncertain"] if uncertain else CONFIG["guidance"][c],
    )
