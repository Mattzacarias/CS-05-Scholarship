"""Shared pytest setup: tests use a temporary database, never your real scholarship.db."""
import os
import tempfile

# This must happen BEFORE app.py is imported, so the app uses the temporary database.
os.environ["DATABASE_PATH"] = os.path.join(tempfile.mkdtemp(), "test_scholarship.db")
os.environ.pop("ADMIN_EMAIL", None)
os.environ.pop("ADMIN_PASSWORD", None)

import pytest


@pytest.fixture
def client():
    """A fresh empty database and a fake browser (test client) for each test."""
    import database as db
    from app import app

    path = db.get_db_path()
    if os.path.exists(path):
        os.remove(path)
    db.init_db()
    app.config["TESTING"] = True
    return app.test_client()
