"""Self-contained browser test fixture. Never connect to the deployed workspace."""

from contextlib import contextmanager
import logging
import os
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server


@contextmanager
def workspace():
    with TemporaryDirectory(prefix="bondam-ui-") as directory:
        database = str(Path(directory) / "test.sqlite")
        # Isolate even initialization performed during imports.
        with patch.dict(os.environ, {"BONDAM_DB": database}):
            import app
            import access

            with patch.dict(app.app.config, {"DATABASE": database}):
                with app.app.app_context():
                    try:
                        credentials = access.bootstrap(doctor_name="doctor")
                    finally:
                        # No request teardown runs for this operator-only context.
                        access.db().close()
                logging.getLogger("werkzeug").setLevel(logging.WARNING)
                server = make_server("127.0.0.1", 0, app.app)
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    with sync_playwright() as pw:
                        browser = getattr(pw, os.getenv("BONDAM_BROWSER", "chromium")).launch()
                        try:
                            yield browser, f"http://127.0.0.1:{server.server_port}/", credentials
                        finally:
                            browser.close()
                finally:
                    server.shutdown()
                    server.server_close()
                    thread.join(timeout=5)


def start_session(page, role, user, password):
    page.get_by_role("button", name=role.title(), exact=True).click()
    page.fill("input[name=user]", user)
    page.fill("input[name=password]", password)
    page.get_by_role("button", name="Sign in", exact=True).click()


def activate(page):
    submit = page.get_by_role("button", name="Set password", exact=True)
    expect(submit).to_be_visible()
    expect(page.locator("[data-id]")).to_have_count(0)
    password = "Aa7!" + secrets.token_hex(12)
    page.fill("input[name=password]", password)
    page.fill("input[name=confirm]", password)
    submit.click()
    return password


def sign_out(page, user):
    page.get_by_role("button", name="Sign out " + user, exact=True).click()
    page.get_by_role("button", name="Sign out", exact=True).click()
    expect(page.get_by_role("button", name="Sign in", exact=True)).to_be_visible()
    expect(page.locator("[data-id]")).to_have_count(0)
