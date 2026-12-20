"""Pytest fixtures for ShopSphere.

Write tests run against an isolated database (shopsphere_test_db).
The live application database (shopsphere_db) is never modified by tests.
"""
import os
import subprocess
import sys
from pathlib import Path

import mysql.connector
import pytest
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

TEST_DB = "shopsphere_test_db"
DB = {
    "host": os.environ.get("DB_HOST", "127.0.0.1"),
    "port": int(os.environ.get("DB_PORT", 3306)),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
}


@pytest.fixture(scope="session")
def test_database():
    """Recreate the isolated test database from schema + setup script."""
    conn = mysql.connector.connect(**DB, autocommit=True)
    cur = conn.cursor()
    cur.execute("DROP DATABASE IF EXISTS `{}`".format(TEST_DB))
    cur.close()
    conn.close()

    env = os.environ.copy()
    env["DB_NAME"] = TEST_DB
    result = subprocess.run(
        [sys.executable, str(ROOT / "setup_db.py")],
        cwd=str(ROOT), env=env, capture_output=True, text=True,
    )
    assert result.returncode == 0, "setup_db.py failed:\n" + result.stdout + result.stderr

    conn = mysql.connector.connect(**DB, database=TEST_DB)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM products")
    count = cur.fetchone()[0]
    cur.close()
    conn.close()
    assert count == 36, "Expected 36 seeded products in the test database"
    yield TEST_DB


@pytest.fixture(scope="session")
def app(test_database):
    from app import app as flask_app

    flask_app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        DB_NAME=test_database,
        SECRET_KEY="test-secret-key",
    )
    yield flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def db_cursor(test_database):
    conn = mysql.connector.connect(**DB, database=test_database, autocommit=True)
    cur = conn.cursor(dictionary=True)
    yield cur
    cur.close()
    conn.close()


@pytest.fixture()
def admin_client(app):
    c = app.test_client()
    resp = c.post("/auth/admin/login",
                  data={"email": "admin@shopsphere.com", "password": "Admin@123"},
                  follow_redirects=True)
    assert b"Welcome, admin" in resp.data
    return c


@pytest.fixture()
def customer_client(app):
    c = app.test_client()
    resp = c.post("/auth/login",
                  data={"email": "customer@shopsphere.com", "password": "Customer@123"},
                  follow_redirects=True)
    assert b"Welcome back" in resp.data
    return c


@pytest.fixture(scope="session")
def live_server(test_database):
    """Run the Flask app on a real port for browser-based E2E tests."""
    import threading
    import time
    import urllib.request

    from app import app as flask_app

    flask_app.config.update(
        TESTING=False,
        WTF_CSRF_ENABLED=True,
        DB_NAME=test_database,
        SECRET_KEY="test-secret-key",
        SERVER_NAME=None,
    )

    port = 5017
    def run():
        flask_app.run(host="127.0.0.1", port=port, use_reloader=False, threaded=True)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    base = "http://127.0.0.1:{}".format(port)
    for _ in range(50):
        try:
            urllib.request.urlopen(base + "/")
            break
        except Exception:
            time.sleep(0.2)
    yield base
