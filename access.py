"""Local account provisioning, server-side sessions and route policy for Fetal Health Risk Assessment."""

import json
import os
import re
import secrets
import sqlite3
import time
from datetime import timedelta

from flask import Blueprint, Flask, abort, current_app, g, request, session
from werkzeug.security import check_password_hash, generate_password_hash

accounts = Blueprint("accounts", __name__)
ROLES = ("admin", "doctor")
IDLE = 30 * 60
ABSOLUTE = 8 * 60 * 60
TEMP_LIFETIME = 7 * 86400
CONTROL_EVENTS = (
    "provision",
    "login",
    "login_failed",
    "logout",
    "password_changed",
    "account_created",
    "account_renamed",
    "account_enabled",
    "account_disabled",
    "role_changed",
    "password_reissued",
)
# A valid hash for an unknown username avoids skipping the expensive verification step.
DUMMY = generate_password_hash(secrets.token_urlsafe(24))


def migrate(conn):
    """Keep legacy owners and password hashes. Public signups start disabled."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, password TEXT NOT NULL)")
        columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
        for name, declaration in {
            "role": "TEXT NOT NULL DEFAULT 'doctor' CHECK(role IN ('doctor','admin'))",
            "enabled": "INTEGER NOT NULL DEFAULT 0",
            "reset": "INTEGER NOT NULL DEFAULT 0",
            "issued": "INTEGER",
            "last_login": "TEXT",
        }.items():
            if name not in columns:
                conn.execute(f"ALTER TABLE users ADD COLUMN {name} {declaration}")
        for statement in (
            "CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT, features TEXT)",
            "CREATE TABLE IF NOT EXISTS patients(id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT NOT NULL, age INTEGER, weeks INTEGER, created TEXT DEFAULT CURRENT_TIMESTAMP)",
            "CREATE TABLE IF NOT EXISTS case_info(case_id INTEGER PRIMARY KEY, patient INTEGER, updated TEXT DEFAULT CURRENT_TIMESTAMP)",
            "CREATE INDEX IF NOT EXISTS case_owner ON cases(owner)",
            "CREATE INDEX IF NOT EXISTS patient_owner ON patients(owner)",
            "CREATE TABLE IF NOT EXISTS audit(time DEFAULT CURRENT_TIMESTAMP, actor TEXT, action TEXT, record TEXT)",
            "CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, name TEXT NOT NULL, created INTEGER, seen INTEGER)",
            "CREATE INDEX IF NOT EXISTS session_owner ON sessions(name)",
            "CREATE TABLE IF NOT EXISTS failures(name TEXT, at INTEGER)",
            "CREATE INDEX IF NOT EXISTS failed_login ON failures(name,at)",
        ):
            conn.execute(statement)
        conn.execute("""CREATE TABLE IF NOT EXISTS assessment_events(
            case_id INTEGER NOT NULL, saved TEXT DEFAULT CURRENT_TIMESTAMP,
            model TEXT NOT NULL, rules TEXT NOT NULL, band TEXT NOT NULL,
            score REAL NOT NULL, predicted INTEGER NOT NULL, confidence REAL NOT NULL)""")
        conn.execute("CREATE INDEX IF NOT EXISTS event_case ON assessment_events(case_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS event_time ON assessment_events(saved)")
        conn.execute("""CREATE TABLE IF NOT EXISTS case_reviews(
            case_id INTEGER NOT NULL, model TEXT NOT NULL, rules TEXT NOT NULL,
            reviewed TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(case_id,model))""")
        conn.execute("PRAGMA user_version=3")
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=10)
        g.db.row_factory = sqlite3.Row
        if g.db.execute("PRAGMA user_version").fetchone()[0] < 3:
            migrate(g.db)
    return g.db


def close_db(_):
    if "db" in g:
        g.db.close()


def audit(action, key="", actor=None):
    db().execute(
        "INSERT INTO audit(actor,action,record) VALUES(?,?,?)", (actor or session["user"], action, key)
    )


def complete(action, key=""):
    audit(action, key)
    db().commit()


def insert_user(user, role):
    temporary = secrets.token_urlsafe(18)
    db().execute(
        "INSERT INTO users(name,password,role,enabled,reset,issued) VALUES(?,?,?,1,1,?)",
        (user, generate_password_hash(temporary), role, int(time.time())),
    )
    return temporary


def bootstrap(doctor_name="Student"):
    """Local operator only. No HTTP registration or first-admin endpoint."""
    if not valid_name(doctor_name):
        raise ValueError("Invalid initial doctor username.")
    conn = db()
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
            raise ValueError("The database already has an administrator.")
        result = {}
        for role in ROLES:
            username = doctor_name if role == "doctor" else role
            while conn.execute(
                "SELECT 1 FROM users WHERE name=? COLLATE NOCASE", (username,)
            ).fetchone():
                username = role + secrets.token_hex(3)
            result[username] = insert_user(username, role)
            audit("provision", username, "local operator")
        return result


def valid_name(name):
    return isinstance(name, str) and name.isalnum() and 3 <= len(name) <= 24


def valid_secret(secret):
    return isinstance(secret, str) and 1 <= len(secret) <= 128


def start_session(username):
    now = int(time.time())
    conn = db()
    conn.execute(
        "DELETE FROM sessions WHERE id=? OR created<=? OR seen<=?",
        (session.get("sid"), now - ABSOLUTE, now - IDLE),
    )
    session.clear()
    session.permanent = True
    session["user"] = username
    session["sid"] = secrets.token_urlsafe(32)
    conn.execute("INSERT INTO sessions VALUES(?,?,?,?)", (session["sid"], username, now, now))


def resolve_user():
    if "sid" not in session:
        return None
    now = int(time.time())
    row = (
        db()
        .execute(
            """SELECT u.*,s.seen FROM sessions s JOIN users u ON u.name=s.name
        WHERE s.id=? AND u.enabled=1 AND u.name=? AND s.created>? AND s.seen>?
        AND (u.reset=0 OR u.issued>?)""",
            (session["sid"], session.get("user"), now - ABSOLUTE, now - IDLE, now - TEMP_LIFETIME),
        )
        .fetchone()
    )
    if not row:
        session.clear()
    return row


def status():
    if g.identity is None:
        return dict(user=None, role=None, reset=False)
    row = g.identity
    return dict(user=row["name"], role=row["role"], reset=bool(row["reset"]))


# Deny unknown API operations. Static assets contain no private data.
PUBLIC = {"static", "home", "health", "accounts.login", "accounts.logout", "accounts.identity"}
ACCESS = {
    "trends": "admin",
    "patient": "doctor",
    "save": "doctor",
    "preview": "doctor",
    "set_review": "doctor",
    "pdf": "doctor",
    "data": "doctor",
    "accounts.users": "admin",
    "accounts.events": "admin",
    "accounts.create": "admin",
    "accounts.update": "admin",
    "accounts.reissue": "admin",
}
WRITES = {
    "set_review",
    "patient",
    "save",
    "accounts.change_password",
    "accounts.create",
    "accounts.update",
    "accounts.reissue",
}


@accounts.before_app_request
def authorize():
    endpoint = request.endpoint
    if not endpoint:
        return
    if request.method == "POST":
        if (
            not request.is_json
            or request.headers.get("X-Bondam") != "1"
            or request.headers.get("Sec-Fetch-Site") == "cross-site"
        ):
            abort(403)
        if not isinstance(request.json, dict):
            abort(400)
    if endpoint == "static" and request.view_args["filename"].lower().endswith(".png"):
        endpoint = "data"
    if endpoint in PUBLIC:
        return
    if endpoint in WRITES:
        db().execute("BEGIN IMMEDIATE")
    g.identity = resolve_user()
    if not g.identity:
        abort(401)
    expected = request.headers.get("X-Workspace")
    if expected is not None and expected != g.identity["name"]:
        abort(401)
    if endpoint != "accounts.change_password":
        if g.identity["reset"] or ACCESS.get(endpoint) != g.identity["role"]:
            abort(403)
    if time.time() - g.identity["seen"] > 15:
        db().execute("UPDATE sessions SET seen=? WHERE id=?", (int(time.time()), session["sid"]))
        if endpoint not in WRITES:
            db().commit()


@accounts.get("/account/session")
def identity():
    # Passive UI checks must not keep an unattended session alive.
    g.identity = resolve_user()
    return status()


def throttle(name):
    now = int(time.time())
    db().execute("DELETE FROM failures WHERE at<=?", (now - 300,))
    if db().execute("SELECT COUNT(*) FROM failures WHERE name=?", (name,)).fetchone()[0] >= 6:
        abort(429)


def failed(name):
    db().execute("INSERT INTO failures VALUES(?,?)", (name, int(time.time())))
    audit("login_failed", actor=name)
    db().commit()
    abort(401)


@accounts.post("/account/login")
def login():
    user, password, role = (request.json.get(k) for k in ("user", "password", "role"))
    if not valid_name(user) or not valid_secret(password) or role not in ROLES:
        abort(401)
    conn = db()
    conn.execute("BEGIN IMMEDIATE")
    throttle(user)
    found = conn.execute("SELECT * FROM users WHERE name=?", (user,)).fetchone()
    correct = check_password_hash(found["password"] if found else DUMMY, password)
    if (
        not found
        or not correct
        or not found["enabled"]
        or role != found["role"]
        or (found["reset"] and (found["issued"] or 0) <= time.time() - TEMP_LIFETIME)
    ):
        failed(user)
    conn.execute("DELETE FROM failures WHERE name=?", (user,))
    conn.execute("UPDATE users SET last_login=CURRENT_TIMESTAMP WHERE name=?", (user,))
    start_session(user)
    g.identity = found
    complete("login")
    return status()


@accounts.post("/account/logout")
def logout():
    if "sid" in session:
        if db().execute("DELETE FROM sessions WHERE id=?", (session["sid"],)).rowcount:
            audit("logout")
        db().commit()
    session.clear()
    return {}


@accounts.post("/account/password")
def change_password():
    current = request.json.get("current")
    new = request.json.get("password")
    user = g.identity["name"]
    if (
        not valid_secret(current)
        or not valid_secret(new)
        or len(new) < 12
        or new == current
        or not new.strip()
    ):
        return {"error": "Choose a different password with 12 to 128 characters."}, 400
    throttle(user)
    if not check_password_hash(g.identity["password"], current):
        failed(user)
    db().execute(
        "UPDATE users SET password=?,reset=0,issued=NULL WHERE name=?",
        (generate_password_hash(new), user),
    )
    db().execute("DELETE FROM failures WHERE name=?", (user,))
    db().execute("DELETE FROM sessions WHERE name=?", (user,))
    start_session(user)
    complete("password_changed")
    return dict(user=user, role=g.identity["role"], reset=False)


@accounts.get("/admin/users")
def users():
    return dict(
        users=[
            dict(
                user=r["name"],
                role=r["role"],
                enabled=bool(r["enabled"]),
                reset=bool(r["reset"]),
                canReissue=r["reset"] == 1,
                lastLogin=r["last_login"],
            )
            for r in db().execute(
                "SELECT name,role,enabled,reset,last_login FROM users ORDER BY name COLLATE NOCASE"
            )
        ]
    )


@accounts.get("/admin/audit")
def events():
    marks = ",".join("?" for _ in CONTROL_EVENTS)
    rows = db().execute(
        f"SELECT time,actor,action,record FROM audit WHERE action IN ({marks}) ORDER BY rowid DESC LIMIT 100",
        CONTROL_EVENTS,
    )
    return dict(events=[dict(r) for r in rows])


@accounts.post("/admin/create")
def create():
    user = request.json.get("user")
    role = request.json.get("role")
    if (
        not isinstance(user, str)
        or not re.fullmatch("[a-zA-Z0-9]{3,24}", user)
        or role not in ROLES
        or set(request.json) != {"user", "role"}
    ):
        abort(400)
    if db().execute("SELECT 1 FROM users WHERE name=? COLLATE NOCASE", (user,)).fetchone():
        return {"error": "That username is already in use."}, 409
    password = insert_user(user, role)
    complete("account_created", user)
    return dict(password=password)


def target_user():
    user = request.json.get("user")
    if not valid_name(user):
        abort(400)
    if user == session["user"]:
        abort(403)
    target = db().execute("SELECT * FROM users WHERE name=?", (user,)).fetchone()
    if not target:
        abort(404)
    return target


@accounts.post("/admin/update")
def update():
    row = target_user()
    user = row["name"]
    if set(request.json) == {"user", "role"} and request.json["role"] in ROLES:
        db().execute("UPDATE users SET role=? WHERE name=?", (request.json["role"], user))
        action = "role_changed"
    elif set(request.json) == {"user", "enabled"} and type(request.json["enabled"]) is bool:
        enabled = request.json["enabled"]
        db().execute("UPDATE users SET enabled=? WHERE name=?", (enabled, user))
        action = "account_enabled" if enabled else "account_disabled"
    else:
        abort(400)
    db().execute("DELETE FROM sessions WHERE name=?", (user,))
    complete(action, user)
    return {}


@accounts.post("/admin/reset")
def reissue():
    row = target_user()
    user = row["name"]
    if set(request.json) != {"user"}:
        abort(400)
    if row["reset"] != 1:
        return {"error": "Only unused temporary credentials can be reissued."}, 409
    password = secrets.token_urlsafe(18)
    db().execute(
        "UPDATE users SET password=?,issued=? WHERE name=?",
        (generate_password_hash(password), int(time.time()), user),
    )
    db().execute("DELETE FROM sessions WHERE name=?", (user,))
    db().execute("DELETE FROM failures WHERE name=?", (user,))
    complete("password_reissued", user)
    return dict(password=password)


def configure(app):
    app.config.update(
        PERMANENT_SESSION_LIFETIME=timedelta(seconds=ABSOLUTE),
        SESSION_REFRESH_EACH_REQUEST=False,
        SESSION_COOKIE_HTTPONLY=True,
    )
    app.teardown_appcontext(close_db)
    app.register_blueprint(accounts)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Local operator account tools")
    parser.add_argument("action", choices=["bootstrap", "recover"])
    parser.add_argument("name", nargs="?")
    args = parser.parse_args()
    tool = Flask(__name__)
    tool.config["DATABASE"] = os.getenv("BONDAM_DB", "cases.sqlite")
    with tool.app_context():
        if args.action == "bootstrap":
            try:
                print(json.dumps(bootstrap()))
            except ValueError as exc:
                parser.error(str(exc))
        else:
            if not valid_name(args.name):
                parser.error("Supply an existing username.")
            with db() as conn:
                conn.execute("BEGIN IMMEDIATE")
                password = secrets.token_urlsafe(18)
                # 2 marks operator recovery. Only the operator may reissue it.
                if not conn.execute(
                    "UPDATE users SET password=?,reset=2,issued=? WHERE name=? AND enabled=1",
                    (generate_password_hash(password), int(time.time()), args.name),
                ).rowcount:
                    parser.error("Unknown or disabled account.")
                conn.execute("DELETE FROM sessions WHERE name=?", (args.name,))
                conn.execute("DELETE FROM failures WHERE name=?", (args.name,))
                audit("password_reissued", args.name, "local operator")
            print(json.dumps({args.name: password}))
