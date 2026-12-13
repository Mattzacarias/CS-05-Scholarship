"""A disposable database for each website test, never the live scholarship.db."""
import pytest


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("ADMIN_EMAIL", "")
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("RENDER", "false")
    import database as db
    from app import app
    db.init_db()
    app.config.update(
        TESTING=True,
        SESSION_COOKIE_SECURE=False,
        DOCUMENT_UPLOAD_FOLDER=str(tmp_path / "private_uploads")
    )
    return app.test_client()
