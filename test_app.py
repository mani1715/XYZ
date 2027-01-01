"""API, model, and permission checks against per-test SQLite databases."""

import json
import sqlite3
import time

import pytest
from werkzeug.security import generate_password_hash

import app
from access import ABSOLUTE, IDLE, TEMP_LIFETIME, bootstrap

v = next(iter(app.examples.values()))["values"]
NEW_PASSWORD = "example-only-password-42"
DENIED = {400, 403, 409}


@pytest.fixture
def database(tmp_path, monkeypatch):
    path = tmp_path / "test.sqlite"
    monkeypatch.setitem(app.app.config, "DATABASE", str(path))
    return path


@pytest.fixture
def passwords(database):
    with app.app.app_context():
        return bootstrap(doctor_name="doctor")


def post(client, path, **body):
    return client.post("/" + path, json=body, headers={"X-Bondam": "1"})


def login(client, user, role, password):
    return post(client, "account/login", user=user, password=password, role=role)


def activate(user, role, password):
    client = app.app.test_client()
    response = login(client, user, role, password)
    assert response.status_code == 200
    assert response.json["user"] == user
    assert response.json["role"] == role
    assert response.json["reset"] is True
    response = post(client, "account/password", current=password, password=NEW_PASSWORD)
    assert response.status_code == 200
    assert client.get("/account/session").json["reset"] is False
    return client


@pytest.fixture
def admin(passwords):
    return activate("admin", "admin", passwords["admin"])


@pytest.fixture
def doctor(passwords):
    return activate("doctor", "doctor", passwords["doctor"])


@pytest.fixture
def colleague(admin):
    response = post(admin, "admin/create", user="colleague", role="doctor")
    assert response.status_code in (200, 201)
    return activate("colleague", "doctor", response.json["password"])


def assert_doctor_routes_blocked(client, status):
    assert client.get("/data").status_code == status
    for path in ("save", "patient", "predict", "pdf", "review"):
        assert post(client, path, values=v).status_code == status, path


def assert_admin_routes_blocked(client, status):
    for path in ("/admin/users", "/admin/audit", "/admin/trends"):
        assert client.get(path).status_code == status, path
    for path in ("admin/create", "admin/update", "admin/reset"):
        assert post(client, path, user="doctor", role="admin").status_code == status, path


def test_no_public_signup_or_private_access(database):
    guest = app.app.test_client()
    assert guest.get("/health").json["status"] == "ready"
    assert guest.get("/account/session").json["user"] is None
    for role in ("doctor", "admin"):
        response = post(guest, "account/create", user="visitor", password=NEW_PASSWORD, role=role)
        assert response.status_code in (403, 404)
    assert_doctor_routes_blocked(guest, 401)
    assert_admin_routes_blocked(guest, 401)
    assert (
        post(guest, "account/password", current=NEW_PASSWORD, password="other-password-99").status_code
        == 401
    )


def test_default_student_account_is_doctor_only(database):
    with app.app.app_context():
        credentials = bootstrap()
    assert set(credentials) == {"Student", "admin"}
    temporary = credentials["Student"]
    client = app.app.test_client()
    assert login(client, "Student", "admin", temporary).status_code == 401
    student = activate("Student", "doctor", temporary)
    assert student.get("/data").status_code == 200
    assert_admin_routes_blocked(student, 403)


def test_bootstrap_and_login_roles(passwords):
    assert passwords["doctor"] != passwords["admin"]
    with app.app.app_context(), pytest.raises(ValueError):
        bootstrap()
    client = app.app.test_client()
    assert login(client, "doctor", "admin", passwords["doctor"]).status_code == 401
    assert login(client, "admin", "doctor", passwords["admin"]).status_code == 401
    assert post(client, "account/login", user="doctor", password=passwords["doctor"]).status_code in (
        400,
        401,
    )
    assert client.get("/account/session").json["user"] is None
    assert login(client, "doctor", "doctor", passwords["doctor"]).json["reset"] is True
    assert_doctor_routes_blocked(client, 403)
    assert login(app.app.test_client(), "doctor", "doctor", "incorrect-password").status_code == 401
    for new in ("too-short", passwords["doctor"], "x" * 129):
        assert (
            post(client, "account/password", current=passwords["doctor"], password=new).status_code
            in DENIED
        )
    assert client.get("/account/session").json["reset"] is True
    assert (
        post(client, "account/password", current=passwords["doctor"], password=NEW_PASSWORD).status_code
        == 200
    )
    assert client.get("/data").status_code == 200
    assert post(client, "account/logout").status_code == 200
    assert client.get("/data").status_code == 401
    assert login(client, "doctor", "doctor", passwords["doctor"]).status_code == 401
    assert login(client, "doctor", "doctor", NEW_PASSWORD).json["reset"] is False


def test_admin_cannot_access_cases_or_change_own_role(admin, doctor):
    assert_doctor_routes_blocked(admin, 403)
    assert_admin_routes_blocked(doctor, 403)
    assert post(admin, "admin/update", user="admin", enabled=False).status_code in DENIED
    assert post(admin, "admin/update", user="admin", role="doctor").status_code in DENIED
    assert post(admin, "admin/create", user="doctor", role="admin").status_code == 409
    assert post(admin, "admin/create", user="another", role="unknown").status_code == 400
    assert post(admin, "admin/reset", user="doctor").status_code in DENIED
    assert admin.post("/admin/create", json={"user": "newuser", "role": "admin"}).status_code == 403
    assert admin.get("/admin/users").status_code == 200
    assert doctor.get("/data").status_code == 200


def test_changing_password_requires_current_password(doctor):
    new_password = "unauthorized-change-94"
    attempt = post(doctor, "account/password", current="wrong-password-here", password=new_password)
    assert attempt.status_code in (400, 401, 403)
    second_session = app.app.test_client()
    assert login(second_session, "doctor", "doctor", new_password).status_code == 401
    assert login(second_session, "doctor", "doctor", NEW_PASSWORD).status_code == 200


def test_admin_can_reissue_pending_credentials_and_assign_roles(admin):
    issued = post(admin, "admin/create", user="newuser", role="admin").json["password"]
    pending = app.app.test_client()
    assert login(pending, "newuser", "admin", issued).json["reset"] is True
    assert_admin_routes_blocked(pending, 403)
    replacement = post(admin, "admin/reset", user="newuser").json["password"]
    assert replacement != issued
    assert pending.get("/account/session").json["user"] is None
    assert login(pending, "newuser", "admin", issued).status_code == 401
    manager = activate("newuser", "admin", replacement)
    assert manager.get("/admin/users").status_code == 200
    assert post(admin, "admin/update", user="newuser", role="doctor").status_code == 200
    assert manager.get("/admin/users").status_code == 401
    assert login(manager, "newuser", "admin", NEW_PASSWORD).status_code == 401
    assert login(manager, "newuser", "doctor", NEW_PASSWORD).status_code == 200
    assert manager.get("/data").status_code == 200
    assert_admin_routes_blocked(manager, 403)


def test_disable_reenable_and_password_changes_revoke_existing_sessions(admin, doctor):
    other = app.app.test_client()
    assert login(other, "doctor", "doctor", NEW_PASSWORD).status_code == 200
    assert post(admin, "admin/update", user="doctor", enabled=False).status_code == 200
    assert doctor.get("/data").status_code == 401
    assert login(doctor, "doctor", "doctor", NEW_PASSWORD).status_code == 401
    assert post(admin, "admin/update", user="doctor", enabled=True).status_code == 200
    # 'other' never contacted the server while its account was disabled.
    assert other.get("/data").status_code == 401
    for client in (doctor, other):
        assert login(client, "doctor", "doctor", NEW_PASSWORD).status_code == 200
    new = "updated-test-password-11"
    assert post(doctor, "account/password", current=NEW_PASSWORD, password=new).status_code == 200
    assert doctor.get("/data").status_code == 200
    assert other.get("/data").status_code == 401


def test_inactivity_absolute_timeout_and_expired_temporary_password(database, passwords, doctor):
    now = int(time.time())
    # Age individual server-side records rather than delaying or changing the machine's clock.
    with sqlite3.connect(database) as db:
        db.execute("UPDATE sessions SET seen=? WHERE name='doctor'", (now - IDLE - 1,))
        db.execute("UPDATE users SET issued=? WHERE name='admin'", (now - TEMP_LIFETIME - 1,))
    assert doctor.get("/account/session").json["user"] is None
    assert login(doctor, "doctor", "doctor", NEW_PASSWORD).status_code == 200
    with sqlite3.connect(database) as db:
        db.execute("UPDATE sessions SET created=? WHERE name='doctor'", (now - ABSOLUTE - 1,))
    assert doctor.get("/data").status_code == 401
    assert login(app.app.test_client(), "admin", "admin", passwords["admin"]).status_code == 401


def test_login_throttle_is_account_scoped_and_expires(database, passwords):
    client = app.app.test_client()
    for _ in range(6):
        assert login(client, "doctor", "doctor", "wrong-password").status_code == 401
    assert login(client, "doctor", "doctor", passwords["doctor"]).status_code == 429
    assert login(app.app.test_client(), "admin", "admin", passwords["admin"]).status_code == 200
    with sqlite3.connect(database) as db:
        db.execute("UPDATE failures SET at=0 WHERE name='doctor'")
    assert login(client, "doctor", "doctor", passwords["doctor"]).status_code == 200


def test_legacy_accounts_require_approval_and_retain_ownership(database):
    original = generate_password_hash(NEW_PASSWORD)
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE users(name TEXT PRIMARY KEY, password TEXT)")
        db.execute("CREATE TABLE cases(id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT, features TEXT)")
        db.execute("INSERT INTO users VALUES ('legacy', ?)", (original,))
        db.execute("INSERT INTO cases(owner,features) VALUES ('legacy', ?)", (json.dumps(v),))
    with app.app.app_context():
        initial = bootstrap()
    admin = activate("admin", "admin", initial["admin"])
    patient_owner = app.app.test_client()
    assert login(patient_owner, "legacy", "doctor", NEW_PASSWORD).status_code == 401
    legacy = next(u for u in admin.get("/admin/users").json["users"] if u["user"] == "legacy")
    assert legacy["enabled"] is False and legacy["role"] == "doctor"
    assert post(admin, "admin/update", user="legacy", enabled=True).status_code == 200
    assert login(patient_owner, "legacy", "doctor", NEW_PASSWORD).status_code == 200
    assert patient_owner.get("/data").json["rows"]["MY-0001"]["values"] == v
    with sqlite3.connect(database) as db:
        assert db.execute("SELECT password FROM users WHERE name='legacy'").fetchone()[0] == original


def test_workbook_matches_served_records_and_shap_reference():
    import numpy as np
    from dataset import X, d, dev, idx, test, y

    assert list(X.columns) == app.keys
    assert d.NSP.value_counts().sort_index().tolist() == app.report["counts"]
    assert len(d) - len(X) == app.report["excluded"]
    assert len(dev) == app.report["development"]
    np.testing.assert_array_equal(app.reference, X.iloc[dev].to_numpy())
    expected_ids = [f"CTG-{i + 1:04d}" for i in idx[test]]
    for records in (app.examples, app.stack_examples):
        assert list(records) == expected_ids
        np.testing.assert_array_equal([row["label"] for row in records.values()], y[test])
        np.testing.assert_array_equal([row["values"] for row in records.values()], X.iloc[test].to_numpy())


def test_group_and_prediction_consistency():
    assert len(app.examples) == app.report["test"]
    for row in app.examples.values():
        app.validate(row["values"])
    pred = app.model.predict([r["values"] for r in app.examples.values()]).flatten()
    assert (pred == [r["prediction"] for r in app.examples.values()]).all()


def test_pathology_threshold_and_primary_override():
    from pathology import SPEC, decision
    from train_pathology import TARGET

    cutoff = SPEC["cutoff"]
    assert all(min(c["recall"]) >= TARGET for c in SPEC["candidates"].values())
    assert SPEC["candidates"][SPEC["model"]]["cutoff"] == cutoff
    assert decision(1, cutoff)["pathologyReview"]
    assert not decision(0, cutoff - 1e-8)["pathologyReview"]
    assert decision(2, 0.0)["pathologyReview"]


@pytest.mark.parametrize("mode", ["cat", "stack"])
def test_pathology_review_on_every_held_out_record(doctor, mode):
    import numpy as np
    from dataset import X, idx, test, y
    from audit_pathology import counts

    data = doctor.get("/data?model=" + mode).json
    records = [data["rows"][f"CTG-{i+1:04d}"] for i in idx[test]]
    scores = app.pathology.scores(X.iloc[test])
    predicted = app.probabilities(X.iloc[test], mode == "stack").argmax(1)
    flags = np.array([r["pathologyReview"] for r in records])
    np.testing.assert_array_equal(predicted, [r["prediction"] for r in records])
    np.testing.assert_allclose(scores, [r["pathologyScore"] for r in records])
    np.testing.assert_array_equal(flags, (predicted == 2) | (scores >= data["pathology"]["cutoff"]))
    audit = json.loads((app.root / "study/pathology-audit.json").read_text())
    assert audit["rules"] == app.VERSION
    assert audit["models"][mode]["prediction"] == counts(y[test] == 2, predicted == 2)
    assert audit["models"][mode]["review"] == counts(y[test] == 2, flags)
    assert audit["models"][mode]["additionalHits"] == ["CTG-0698", "CTG-1728"]
    assert audit["models"][mode]["missed"] == ["CTG-0598"]
    assert audit["models"][mode]["review"]["fp"] == 25


def test_pathology_review_uses_measurements_for_previews_and_saved_rows(doctor):
    for case, flag in [("CTG-0598", False), ("CTG-0698", True), ("CTG-0407", True)]:
        values = app.examples[case]["values"]
        result = post(doctor, "predict", model="cat", values=values).json
        assert "label" not in result and result["pathologyReview"] is flag
        assert result["prediction"] == app.examples[case]["prediction"]
        assert result["pathologyScore"] == app.examples[case]["pathologyScore"]
        shap = result["pathologyShap"]
        assert len(shap["factors"]) == 19
        assert shap["base"] + sum(f["points"] for f in shap["factors"]) == pytest.approx(
            100 * result["pathologyScore"], abs=1e-6)
        key = post(doctor, "save", model="cat", values=values).json["key"]
        saved = doctor.get("/data").json["rows"][key]
        assert "label" not in saved and saved["pathologyReview"] is flag
        assert post(doctor, "pdf", key=key, values=values).data.startswith(b"%PDF")


def test_prediction(doctor):
    r = post(doctor, "predict", values=v).json
    assert sum(r["probabilities"]) == pytest.approx(1)
    raw = app.model.predict([v], prediction_type="RawFormulaVal")
    assert r["base"] + sum(r["effects"]) == pytest.approx(raw[0, r["prediction"]])
    assert post(doctor, "pdf", values=v).data.startswith(b"%PDF")


def test_validation(doctor):
    for bad in [[], [None] * 21, v[:-1] + [3], [-1] + v[1:], v[:11] + [12] + v[12:]]:
        assert post(doctor, "predict", values=bad).status_code == 400
    assert doctor.post("/predict", json={"values": v}).status_code == 403


def test_accounts(doctor, colleague):
    key = post(doctor, "save", values=v).json["key"]
    assert key not in colleague.get("/data").json["rows"]
    assert post(colleague, "save", key=key, delete=True).status_code == 404
    assert post(colleague, "save", key=key, values=v).status_code == 404
    assert post(doctor, "save", key=key, values=[140] + v[1:]).status_code == 200
    post(doctor, "account/logout")
    assert login(doctor, "doctor", "doctor", NEW_PASSWORD).status_code == 200
    assert doctor.get("/data").json["rows"][key]["values"][0] == 140
    assert post(doctor, "save", key=key, delete=True).status_code == 200
    assert key not in doctor.get("/data").json["rows"]


def test_stack(doctor):
    result = post(doctor, "predict", model="stack", values=v).json
    assert len(result["lime"]) == 21
    assert result["contrastClass"] != result["prediction"]
    assert app.stack.predict_proba([result["contrast"]]).argmax() == result["contrastClass"]
    assert sum(result["effects"]) + result["base"] == pytest.approx(result["steps"][-1]["end"])
    assert result["prediction"] == next(iter(app.stack_examples.values()))["prediction"]
    assert doctor.get("/health").json["status"] == "ready"
    assert post(doctor, "pdf", model="stack", values=v).data.startswith(b"%PDF")


def test_grouped_splits():
    from dataset import dev, test, g, y
    from ensemble import folds

    assert set(g[dev]).isdisjoint(g[test])
    for seed in [129, 317, 73]:
        for a, b in folds(y[dev], g[dev], seed):
            assert set(g[dev[a]]).isdisjoint(g[dev[b]])


def test_simulated_profiles_and_report_ownership(doctor, colleague, admin, passwords):
    assert post(doctor, "patient", age=-1).status_code == 400
    pid = post(doctor, "patient", age=31, weeks=28).json["key"]
    assert pid not in colleague.get("/data").json["patients"]
    assert post(colleague, "patient", key=pid, delete=True).status_code == 404
    assert post(colleague, "patient", key=pid, age=34).status_code == 404
    assert post(colleague, "save", values=v, patient=pid).status_code == 404
    wrong_account = doctor.post(
        "/save", json={"values": v}, headers={"X-Bondam": "1", "X-Workspace": "colleague"}
    )
    assert wrong_account.status_code == 401
    key = post(doctor, "save", values=v, patient=pid).json["key"]
    assert doctor.get("/data").json["rows"][key]["patient"] == pid
    assert post(colleague, "pdf", key=key, values=v).status_code == 404
    assert post(admin, "pdf", key=key, values=v).status_code == 403
    assert post(doctor, "pdf", key=key, values=v).data.startswith(b"%PDF")
    assert post(doctor, "patient", key=pid, delete=True).status_code == 200
    assert doctor.get("/data").json["rows"][key]["patient"] is None
    log = admin.get("/admin/audit")
    assert log.status_code == 200 and log.json["events"]
    assert key not in log.text and pid not in log.text
    for response in (log, admin.get("/admin/users")):
        for sensitive in [NEW_PASSWORD, *passwords.values(), "scrypt:", "pbkdf2:"]:
            assert sensitive not in response.text


def test_operator_recovery_is_not_an_admin_takeover(database, admin, doctor):
    with sqlite3.connect(database) as conn:
        conn.execute("UPDATE users SET reset=2, issued=? WHERE name='doctor'", (int(time.time()),))
    doctor_row = next(r for r in admin.get("/admin/users").json["users"] if r["user"] == "doctor")
    assert doctor_row["reset"] and not doctor_row["canReissue"]
    assert post(admin, "admin/reset", user="doctor").status_code == 409
    assert_doctor_routes_blocked(doctor, 403)


def test_research_charts_doctor_only(admin, doctor):
    url = "/static/reliability.png"
    assert app.app.test_client().get(url).status_code == 401
    assert admin.get(url).status_code == 403
    assert doctor.get(url).status_code == 200


def test_trends_permissions_and_history(database, admin, doctor, colleague):
    def rows():
        months = admin.get("/admin/trends").json["months"]
        assert len(months) == 6 and all(
            set(m) == {"month", "low", "intermediate", "high"} for m in months
        )
        return months

    assert doctor.get("/admin/trends").status_code == 403
    assert rows()[-1]["low"] == 0
    result = post(doctor, "predict", values=v).json
    assert result["ruleVersion"] and result["modelVersion"] and result["recommendation"]
    key = post(doctor, "save", values=v, band="High").json["key"]
    assert rows()[-1][result["band"].lower()] == 1
    assert post(doctor, "save", values=v, key=key, model="invalid").status_code == 400
    assert post(doctor, "save", values=v, key=key, model="stack").status_code == 200
    with sqlite3.connect(database) as conn:
        assert conn.execute("SELECT count(DISTINCT model) FROM assessment_events").fetchone()[0] == 2
        conn.execute(
            "UPDATE assessment_events SET saved=date('now','start of month','-1 month') WHERE rowid=1"
        )
    assert post(colleague, "save", key=key, delete=True).status_code == 404
    assert rows()[-2][result["band"].lower()] == 1
    assert post(doctor, "save", key=key, delete=True).status_code == 200
    assert all(m["low"] + m["intermediate"] + m["high"] == 0 for m in rows())


def test_version_one_upgrade(database, doctor):
    key = post(doctor, "save", values=v).json["key"]
    with sqlite3.connect(database) as conn:
        conn.execute("DROP TABLE assessment_events")
        conn.execute("PRAGMA user_version=1")
    assert key in doctor.get("/data").json["rows"]
    with sqlite3.connect(database) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 3
        assert conn.execute("SELECT count(*) FROM assessment_events").fetchone()[0] == 0


def test_grouped_shap_on_known_model():
    import numpy as np
    from explain import permutation_shap, INDEX_GROUPS

    source = app.reference[:27]
    query = np.asarray(v)

    def synthetic_score(rows):
        np.testing.assert_allclose(rows[:, 13] - rows[:, 12], rows[:, 11])
        return rows[:, 0] * rows[:, 7] + 5 * rows[:, 12] - 3 * rows[:, 11]

    base, effects = permutation_shap(query, source, synthetic_score)
    expected = np.zeros(len(INDEX_GROUPS))
    expected[0] = ((query[0]-source[:, 0]) * (query[7]+source[:, 7]) / 2).mean()
    expected[7] = ((query[7]-source[:, 7]) * (query[0]+source[:, 0]) / 2).mean()
    expected[11] = 5 * (query[12]-source[:, 12]).mean() - 3 * (query[11]-source[:, 11]).mean()
    np.testing.assert_allclose(effects, expected, atol=1e-9)
    assert base == pytest.approx(synthetic_score(source).mean())
    assert base + effects.sum() == pytest.approx(synthetic_score(query[None])[0])


@pytest.mark.parametrize("mode", ["cat", "stack"])
def test_index_shap_scores(doctor, mode):
    import numpy as np

    probabilities = app.probabilities(app.reference, mode == "stack")
    base = (probabilities @ [0, 50, 100]).mean()
    for case, band in [("CTG-0013", "Low"), ("CTG-0598", "Intermediate"), ("CTG-0021", "High")]:
        values = app.examples[case]["values"]
        result = post(doctor, "predict", model=mode, values=values).json
        s = result["indexShap"]
        factors = s["factors"]
        assert s["referenceCount"] == len(app.reference)
        assert s["base"] == pytest.approx(base)
        assert band == result["band"]
        assert len(factors) == 19
        assert sorted(i for f in factors for i in f["indices"]) == list(range(21))
        assert [11, 12, 13] in [f["indices"] for f in factors]
        impacts = np.array([f["points"] for f in factors])
        assert np.isfinite(impacts).all() and np.all(np.diff(abs(impacts)) <= 0)
        assert base + impacts.sum() == pytest.approx(result["score"], abs=1e-7)
        assert len(set(s["highlights"])) == 3
        if min(impacts) < -0.05 and max(impacts) > 0.05:
            choices = impacts[s["highlights"]]
            assert min(choices) < 0 < max(choices)
        if case == "CTG-0021":
            assert factors[0]["indices"] == [6] and impacts[0] > 0
            again = app.predict(values, use_stack=mode == "stack")
            assert [f["points"] for f in again["indexShap"]["factors"]] == pytest.approx(impacts)
        summary = app.predict(values, details=False, use_stack=mode == "stack")
        assert "indexShap" not in summary and summary["score"] == pytest.approx(result["score"])




def test_revision_review_is_private_and_model_specific(doctor, admin, colleague, database):
    key = post(doctor, "save", values=v).json["key"]
    def snapshot(mode="cat"):
        return doctor.get("/data?model="+mode).json["rows"][key]
    row = snapshot()
    assert row["revision"] == 1 and row["reviewed"] is None
    body = dict(key=key, reviewed=True, revision=1, model="cat",
                modelVersion=row["modelVersion"], ruleVersion=row["ruleVersion"])
    assert post(admin, "review", **body).status_code == 403
    assert post(colleague, "review", **body).status_code == 404
    for mod in ({"key":"CTG-0021"},{"reviewed":1},{"revision":False},{"model":"other"}):
        assert post(doctor, "review", **(body|mod)).status_code == 400
    for mod in ({"revision":0},{"model":"stack"},{"modelVersion":"old"},{"ruleVersion":"old"}):
        assert post(doctor, "review", **(body|mod)).status_code == 409
    assert post(doctor, "review", **body).status_code == 200
    assert snapshot()["reviewed"] and snapshot("stack")["reviewed"] is None
    assert post(doctor, "review", **(body|{"reviewed":False})).status_code == 200
    assert not snapshot()["reviewed"]
    assert post(doctor, "review", **body).status_code == 200
    assert post(doctor, "save", key=key, values=v).status_code == 200
    assert snapshot()["revision"] == 2 and snapshot()["reviewed"] is None
    assert post(doctor, "review", **body).status_code == 409
    assert post(doctor, "review", **(body|{"revision":2})).status_code == 200
    assert key not in admin.get("/admin/audit").text
    assert post(doctor, "save", key=key, delete=True).status_code == 200
    with sqlite3.connect(database) as conn:
        assert not conn.execute("SELECT * FROM case_reviews").fetchall()
        assert conn.execute("SELECT count(*) FROM audit WHERE action='case_reviewed'").fetchone()[0] == 3


def test_review_upgrade_preserves_prior_saves(doctor, database):
    key = post(doctor,"save", values=v).json["key"]
    with sqlite3.connect(database) as conn:
        conn.execute("DROP TABLE case_reviews")
        conn.execute("PRAGMA user_version=2")
    row=doctor.get("/data").json["rows"][key]
    assert row["values"] == v and row["revision"] == 1 and row["reviewed"] is None
    with sqlite3.connect(database) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 3

