from access import configure, db, complete as audit
import os, joblib, numpy as np
from explain import explain, index_explanation, waterfall
import csv, json, secrets
from pathlib import Path
from flask import Flask, request, session, abort, send_file, g

from catboost import CatBoostClassifier, Pool
from scipy.special import softmax
from report_pdf import render
from rules import CONFIG, MODELS, VERSION, review
import pathology

app = Flask(__name__)
app.config.update(
    SESSION_COOKIE_NAME=(
        "bondam_container" if os.getenv("BONDAM_DB") == "/state/cases.sqlite" else "bondam_local"
    ),
    SECRET_KEY=secrets.token_hex(32),
    SESSION_COOKIE_SAMESITE="Strict",
    MAX_CONTENT_LENGTH=32768,
    DATABASE=os.getenv("BONDAM_DB", "cases.sqlite"),
)
configure(app)
root = Path(__file__).parent / "artifacts"
report = json.loads((root / "report.json").read_text())
model = CatBoostClassifier()
model.load_model(str(root / "model.cbm"))
keys = model.feature_names_
labels = ["Normal", "Suspect", "Pathological"]
names = [
    "Baseline FHR (bpm)",
    "Accelerations / s",
    "Fetal movements / s",
    "Contractions / s",
    "Light decelerations / s",
    "Severe decelerations / s",
    "Prolonged decelerations / s",
    "Abnormal STV (%)",
    "Mean STV",
    "Abnormal LTV (%)",
    "Mean LTV",
    "Histogram width",
    "Histogram minimum",
    "Histogram maximum",
    "Histogram peaks",
    "Histogram zeros",
    "Histogram mode",
    "Histogram mean",
    "Histogram median",
    "Histogram variance",
    "Histogram tendency",
]
examples = {}
for row in csv.DictReader((root / "examples.csv").open()):
    examples["CTG-" + row["source"].zfill(4)] = dict(
        values=[float(row[k]) for k in keys],
        label=int(row["label"]),
        prediction=int(row["prediction"]),
        confidence=float(row["confidence"]),
        score=float(row["score"]),
    )

stack = joblib.load(root / "stack.joblib")
assert keys == stack.features
if keys != pathology.SPEC["features"]:
    raise ValueError("Pathological review features are out of order")
validation = json.loads((root / "validation.json").read_text())
validation.update(json.loads((root / "experiments.json").read_text()))
reference = np.loadtxt(root / "reference.csv", delimiter=",", skiprows=1)
ref_classes = stack.predict_proba(reference).argmax(1)
stack_examples = {}
for (key, row), p in zip(
    examples.items(), stack.predict_proba([r["values"] for r in examples.values()])
):
    stack_examples[key] = dict(
        row, prediction=int(p.argmax()), confidence=float(p.max()), score=float(p @ [0, 50, 100])
    )
assert sum(r["label"] == r["prediction"] for r in stack_examples.values()) == round(
    len(examples) * validation["results"]["Stack"]["accuracy"]
)
for key, score in zip(examples, pathology.scores([r["values"] for r in examples.values()])):
    for records in (examples, stack_examples):
        records[key].update(pathology.decision(records[key]["prediction"], score))


@app.get("/health")
def health():
    return dict(status="ready", models=["CatBoost v1", "Stack v2"])


@app.after_request
def private_response(response):
    if request.endpoint != "static" or request.path.lower().endswith(".png"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.get("/")
def home():
    return app.send_static_file("index.html")


def validate(v):
    if not isinstance(v, list) or len(v) != 21:
        abort(400)
    for i, n in enumerate(v):
        if type(n) not in (int, float) or not (-1 if i == 20 else 0) <= n <= (
            1 if i in (1, 2, 3, 4, 5, 6, 20) else 100 if i in (7, 9) else 10000 if i == 19 else 300
        ):
            abort(400)
        if i not in (1, 2, 3, 4, 5, 6, 8, 10) and n != int(n):
            abort(400)
    if not v[0] or v[13] - v[12] != v[11]:
        abort(400)
    return v


def probabilities(batch, use_stack):
    if use_stack:
        return stack.predict_proba(batch)
    raw = model.predict(batch, prediction_type="RawFormulaVal", thread_count=2)
    return softmax(raw / report["temp"], axis=1)


def predict(v, details=True, use_stack=False):
    p = probabilities([v], use_stack)[0]
    c = int(p.argmax())

    result = dict(
        values=v,
        confidence=float(p[c]),
        prediction=c,
        probabilities=p.tolist(),
        **pathology.decision(c, pathology.scores([v])[0]),
        **review(p, "stack" if use_stack else "cat"),
    )
    if result["pathologyReview"]:
        result["review"] = "Pathological review flagged" + (" / Low confidence" if result["uncertain"] else "")
        result["recommendation"] = "Compare both model outputs with the source independently. This flag is for research review only."
    if details:
        result["pathologyCutoff"] = pathology.SPEC["cutoff"]
        result["pathologyModel"] = pathology.SPEC["model"]
        result["pathologyShap"] = pathology.explain_review(v, reference)
        if use_stack:
            phi = stack.contributions([v])[0, c]
            result.update(explain(stack, reference, ref_classes, v, c))
        else:
            phi = model.get_feature_importance(Pool([v]), type="ShapValues")[0, c]
        result.update(base=float(phi[-1]), effects=phi[:-1].tolist())
        result["steps"] = waterfall(result, names)

        def index_scores(batch):
            prob = probabilities(batch, use_stack)
            return 50 * prob[:, 1] + 100 * prob[:, 2]

        result["indexShap"] = index_explanation(v, reference, index_scores)
    return result


@app.get("/data")
def data():
    use_stack = request.args.get("model") == "stack"
    source = stack_examples if use_stack else examples
    rows = {k: dict(v, uncertain=v["confidence"] < CONFIG["confidence"]) for k, v in source.items()}
    patients = {}
    if "user" in session:
        owner = (session["user"],)
        for i, age, weeks, created in db().execute(
            "SELECT id,age,weeks,created FROM patients WHERE owner=? ORDER BY id DESC", owner
        ):
            patients[f"PT-{i:04}"] = dict(age=age, weeks=weeks, created=created)
        for i, features, patient_id, updated, revision, reviewed in db().execute(
            """SELECT c.id,c.features,i.patient,i.updated,
               (SELECT count(*) FROM assessment_events e WHERE e.case_id=c.id),r.reviewed
               FROM cases c LEFT JOIN case_info i ON i.case_id=c.id
               LEFT JOIN case_reviews r ON r.case_id=c.id AND r.model=? AND r.rules=?
               WHERE c.owner=? ORDER BY i.updated DESC,c.id DESC""",
            (MODELS["stack" if use_stack else "cat"], VERSION, session["user"]),
        ):
            rows[f"MY-{i:04}"] = dict(
                predict(json.loads(features), False, use_stack),
                patient=f"PT-{patient_id:04}" if patient_id else None,
                updated=updated, revision=revision, reviewed=reviewed,
            )
    return dict(
        rows=rows,
        pathology={k: pathology.SPEC[k] for k in ("model", "cutoff", "target")},
        cutoff=CONFIG["confidence"],
        role=g.identity["role"],
        user=session["user"],
        patients=patients,
        report=report,
        validation=validation,
        names=names,
        keys=keys,
        labels=labels,
    )


def owned_patient(key):
    if (
        not isinstance(key, str)
        or not key.startswith("PT-")
        or not key[3:].isascii()
        or not key[3:].isdigit()
    ):
        abort(400)
    found = (
        db()
        .execute("SELECT id FROM patients WHERE id=? AND owner=?", (key[3:], session["user"]))
        .fetchone()
    )
    if not found:
        abort(404)
    return found[0]


@app.post("/patient")
def patient():
    key = request.json.get("key")
    age, weeks = request.json.get("age"), request.json.get("weeks")
    if request.json.get("delete") is True:
        i = owned_patient(key)
        db().execute("UPDATE case_info SET patient=NULL WHERE patient=?", (i,))
        db().execute("DELETE FROM patients WHERE id=?", (i,))
        audit("patient_delete", key)
        return {}
    for value, limit in [(age, 120), (weeks, 50)]:
        if value is not None and (type(value) is not int or not 1 <= value <= limit):
            abort(400)
    if key is None:
        i = (
            db()
            .execute(
                "INSERT INTO patients(owner,age,weeks) VALUES(?,?,?)", (session["user"], age, weeks)
            )
            .lastrowid
        )
        key = f"PT-{i:04}"
    else:
        db().execute("UPDATE patients SET age=?,weeks=? WHERE id=?", (age, weeks, owned_patient(key)))
    audit("patient_save", key)
    return dict(key=key)


def requested_stack():
    name = request.json.get("model", "cat")
    if name not in ("cat", "stack"):
        abort(400)
    return name == "stack"


@app.get("/admin/trends")
def trends():
    # Six calendar months, including zero counts. Never return case or user identifiers.
    rows = db().execute("""WITH RECURSIVE months(m) AS (
        SELECT date('now','start of month','-5 months')
        UNION ALL SELECT date(m,'+1 month') FROM months WHERE m < date('now','start of month'))
        SELECT substr(m,1,7) AS month, count(CASE WHEN band='Low' THEN 1 END) AS low,
        count(CASE WHEN band='Intermediate' THEN 1 END) AS intermediate,
        count(CASE WHEN band='High' THEN 1 END) AS high
        FROM months LEFT JOIN assessment_events ON saved>=m AND saved<date(m,'+1 month')
        GROUP BY m ORDER BY m""")
    return dict(months=[dict(row) for row in rows])


@app.post("/predict")
def preview():
    return predict(validate(request.json.get("values")), use_stack=requested_stack())


@app.post("/save")
def save():
    key = request.json.get("key")
    owner = session["user"]
    delete = request.json.get("delete") is True
    if not delete:
        payload = json.dumps(validate(request.json.get("values")))
    if key:
        if not isinstance(key, str) or not key.startswith("MY-") or not key[3:].isdigit():
            abort(400)
        where = " WHERE id=? AND owner=?"
        args = (key[3:], owner)
        cur = (
            db().execute("DELETE FROM cases" + where, args)
            if delete
            else db().execute("UPDATE cases SET features=?" + where, (payload, *args))
        )
        if not cur.rowcount:
            abort(404)
    elif not delete:
        cur = db().execute("INSERT INTO cases(owner,features) VALUES(?,?)", (owner, payload))
        key = f"MY-{cur.lastrowid:04}"
    else:
        abort(400)
    # Reviews are tied to a saved input set, never copied to a new revision.
    db().execute("DELETE FROM case_reviews WHERE case_id=?", (key[3:],))
    if delete:
        db().execute("DELETE FROM assessment_events WHERE case_id=?", (key[3:],))
        db().execute("DELETE FROM case_info WHERE case_id=?", (key[3:],))
    else:
        record = request.json.get("patient")
        link = owned_patient(record) if record is not None else None
        db().execute(
            """INSERT INTO case_info(case_id,patient) VALUES(?,?)
            ON CONFLICT(case_id) DO UPDATE SET updated=CURRENT_TIMESTAMP,
            patient=CASE WHEN ? THEN excluded.patient ELSE case_info.patient END""",
            (key[3:], link, "patient" in request.json),
        )
        result = predict(json.loads(payload), False, requested_stack())
        db().execute(
            """INSERT INTO assessment_events
            (case_id,model,rules,band,score,predicted,confidence) VALUES (?,?,?,?,?,?,?)""",
            (
                key[3:],
                result["modelVersion"],
                result["ruleVersion"],
                result["band"],
                result["score"],
                result["prediction"],
                result["confidence"],
            ),
        )
    audit("delete" if delete else "save", key)
    return dict(key=key)


@app.post("/review")
def set_review():
    """Record a private workflow acknowledgement for the displayed model and revision."""
    item = request.json
    key, done, revision = item.get("key"), item.get("reviewed"), item.get("revision")
    if (not isinstance(key, str) or not key.startswith("MY-") or not key[3:].isascii()
            or not key[3:].isdigit() or len(key) > 22 or type(done) is not bool
            or type(revision) is not int or item.get("model") not in ("cat", "stack")):
        abort(400)
    model_id = MODELS["stack" if requested_stack() else "cat"]
    case_id = key[3:]
    current = db().execute(
        """SELECT (SELECT count(*) FROM assessment_events WHERE case_id=cases.id)
           FROM cases WHERE id=? AND owner=?""", (case_id, session["user"])
    ).fetchone()
    if not current:
        abort(404)
    if (current[0] != revision or item.get("modelVersion") != model_id
            or item.get("ruleVersion") != VERSION):
        abort(409)
    if done:
        db().execute(
            """INSERT INTO case_reviews(case_id,model,rules) VALUES(?,?,?)
               ON CONFLICT(case_id,model) DO UPDATE SET rules=excluded.rules,reviewed=CURRENT_TIMESTAMP
               WHERE case_reviews.rules != excluded.rules""", (case_id, model_id, VERSION))
    else:
        db().execute("DELETE FROM case_reviews WHERE case_id=? AND model=?", (case_id, model_id))
    audit("case_reviewed" if done else "case_reopened", key)
    return dict(key=key, reviewed=done)


@app.post("/pdf")
def pdf():
    r = predict(validate(request.json.get("values")), use_stack=requested_stack())
    key = request.json.get("key")
    patient_code = None
    if key is None:
        key = "Preview"
    elif not isinstance(key, str):
        abort(400)
    elif key in examples:
        if r["values"] != examples[key]["values"]:
            abort(409)
        r["label"] = examples[key]["label"]
    elif key.startswith("MY-") and key[3:].isdigit() and "user" in session:
        saved = (
            db()
            .execute(
                "SELECT features,patient FROM cases LEFT JOIN case_info ON id=case_id WHERE id=? AND owner=?",
                (key[3:], session["user"]),
            )
            .fetchone()
        )
        if not saved or r["values"] != json.loads(saved[0]):
            abort(404)
        if saved[1]:
            patient_code = f"Simulated patient PT-{saved[1]:04}"
    else:
        abort(404)
    stream = render(r, names, keys, labels, key, patient_code)
    return send_file(
        stream, mimetype="application/pdf", as_attachment=True, download_name="Fetal-Health-Risk-Assessment-CTG.pdf"
    )


if __name__ == "__main__":
    app.run(port=5050)
