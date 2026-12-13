"""Seed script tests: required sample-data counts, repeatability and auto-seed."""
import pytest

import database as db


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "seed.db"))
    monkeypatch.setenv("UPLOAD_FOLDER", str(tmp_path / "private_uploads"))
    db.init_db()


def _count(table):
    return db.run_query(f"SELECT COUNT(*) AS total FROM {table}", fetch="one")["total"]


def test_seed_creates_twenty_users_per_role(fresh_db):
    from scripts.seed import seed
    seed()
    for role in ("applicant", "admin", "committee"):
        row = db.run_query("SELECT COUNT(*) AS total FROM users WHERE role = ?", (role,), fetch="one")
        assert row["total"] >= 20, role


def test_seed_fills_every_main_table_with_twenty_records(fresh_db):
    from scripts.seed import seed
    seed()
    for table in ("applications", "committee_reviews", "final_decisions", "audit_logs",
                  "activity_logs", "committee_conflicts", "pipeline_runs", "pipeline_results"):
        assert _count(table) >= 20, table


def test_seed_is_repeatable(fresh_db):
    from scripts.seed import seed
    seed()
    before = {t: _count(t) for t in ("users", "applications", "final_decisions", "committee_conflicts")}
    seed()
    after = {t: _count(t) for t in before}
    assert before == after


def test_seed_leaves_work_for_committee_and_coordinator(fresh_db):
    from scripts.seed import seed, RETURNED, RE_EVALUATED
    seed()
    committee_waiting = db.run_query(
        "SELECT COUNT(*) AS total FROM committee_reviews WHERE review_status = 'Available'", fetch="one")
    assert committee_waiting["total"] == len(RETURNED - RE_EVALUATED)
    assert len(db.get_coordinator_queue()) == len(RE_EVALUATED)


def test_seeded_passwords_are_hashed(fresh_db):
    from scripts.seed import seed, PASSWORD
    seed()
    user = db.get_user_by_email("demo.committee01@example.test")
    assert user["password_hash"] != PASSWORD
    assert db.verify_login("demo.committee01@example.test", PASSWORD) is not None


def test_seed_if_empty_runs_once(fresh_db):
    from scripts.seed import seed_if_empty
    assert seed_if_empty() is True
    assert seed_if_empty() is False


def test_auto_seed_runs_at_startup_when_enabled(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "auto.db"))
    monkeypatch.setenv("UPLOAD_FOLDER", str(tmp_path / "auto_private_uploads"))
    monkeypatch.setenv("AUTO_SEED", "true")
    monkeypatch.setenv("ADMIN_EMAIL", "")
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    monkeypatch.setenv("APP_ENV", "development")
    import app as app_module
    app_module.bootstrap()
    assert _count("users") == 60
    assert _count("final_decisions") == 20


def test_auto_seed_is_off_by_default(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "plain.db"))
    monkeypatch.setenv("UPLOAD_FOLDER", str(tmp_path / "plain_private_uploads"))
    monkeypatch.delenv("AUTO_SEED", raising=False)
    monkeypatch.setenv("ADMIN_EMAIL", "")
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    monkeypatch.setenv("APP_ENV", "development")
    import app as app_module
    app_module.bootstrap()
    assert _count("users") == 0


def test_coordinator_can_open_seeded_review_queue(tmp_path, monkeypatch):
    import re
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "queue.db"))
    monkeypatch.setenv("UPLOAD_FOLDER", str(tmp_path / "queue_private_uploads"))
    monkeypatch.setenv("ADMIN_EMAIL", "")
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("AUTO_SEED", "")
    from scripts.seed import seed, PASSWORD
    import app as app_module
    seed()
    app_module.app.config.update(TESTING=True, SESSION_COOKIE_SECURE=False)
    client = app_module.app.test_client()
    token = re.search(r'name="csrf_token" value="([^"]+)"', client.get("/login").get_data(as_text=True)).group(1)
    client.post("/login", data={"email": "demo.admin01@example.test", "password": PASSWORD, "csrf_token": token})
    page = client.get("/admin").get_data(as_text=True)
    assert 'id="coordinator-queue"' in page
    links = re.findall(r'href="(/admin/reviews/\d+)"', page)
    assert len(links) == 2
    assert client.get(links[0]).status_code == 200
