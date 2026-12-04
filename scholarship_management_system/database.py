"""
database.py - Everything that talks to SQLite.

PYTHON CONCEPTS DEMONSTRATED IN THIS FILE
  * Exception handling : every query is wrapped in try/except sqlite3.Error and
                         turned into our own DatabaseError with a friendly message
  * Dictionaries       : database rows are converted to dictionaries
  * Functions          : one small function per database job
"""
import os
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class DatabaseError(Exception):
    """Our own exception, raised when the database cannot do what we asked."""


def get_db_path():
    # DATABASE_PATH can be set as an environment variable (used on Render and in tests).
    return os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "scholarship.db"))


def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name     TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('applicant', 'admin')),
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS applications (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL UNIQUE,
    full_name      TEXT NOT NULL,
    email          TEXT NOT NULL,
    contact_number TEXT NOT NULL,
    address        TEXT NOT NULL,
    course         TEXT NOT NULL,
    year_level     TEXT NOT NULL,
    gwa            REAL NOT NULL CHECK (gwa >= 1.0 AND gwa <= 5.0),
    annual_income  REAL NOT NULL CHECK (annual_income >= 0),
    status         TEXT NOT NULL DEFAULT 'Pending'
                   CHECK (status IN ('Pending', 'Approved', 'Rejected', 'For Review')),
    decision_note  TEXT NOT NULL DEFAULT '',
    created_at     TEXT NOT NULL,
    updated_at     TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS scholarship_settings (
    id                 INTEGER PRIMARY KEY CHECK (id = 1),
    scholarship_type   TEXT NOT NULL DEFAULT 'standard',
    max_gwa            REAL NOT NULL,
    max_income         REAL NOT NULL,
    required_residency TEXT NOT NULL DEFAULT '',
    academic_weight    REAL NOT NULL,
    financial_weight   REAL NOT NULL,
    updated_at         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pipeline_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id INTEGER,
    full_name TEXT NOT NULL,
    eligible INTEGER NOT NULL,
    rank_position INTEGER,
    academic_score REAL NOT NULL,
    financial_score REAL NOT NULL,
    total_score REAL NOT NULL,
    reasons_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    status TEXT NOT NULL,
    stages_json TEXT NOT NULL,
    records_in INTEGER NOT NULL DEFAULT 0,
    records_out INTEGER NOT NULL DEFAULT 0,
    duration_ms REAL NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id INTEGER NOT NULL,
    applicant_name TEXT NOT NULL,
    decision       TEXT NOT NULL,
    admin_id       INTEGER NOT NULL,
    admin_name     TEXT NOT NULL,
    comments       TEXT NOT NULL,
    created_at     TEXT NOT NULL,
    FOREIGN KEY (application_id) REFERENCES applications (id),
    FOREIGN KEY (admin_id) REFERENCES users (id)
);
"""

DEFAULT_SETTINGS = {
    "scholarship_type": "standard",
    "max_gwa": 2.0,
    "max_income": 250000.0,
    "required_residency": "",
    "academic_weight": 60.0,
    "financial_weight": 40.0,
}


def get_connection():
    try:
        conn = sqlite3.connect(get_db_path())
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")  # make SQLite enforce foreign keys
        return conn
    except sqlite3.Error as error:
        raise DatabaseError("Could not open the database.") from error


def run_query(sql, params=(), fetch=None):
    """
    Run one SQL statement safely.
    fetch="all" -> list of dictionaries, fetch="one" -> one dictionary or None,
    fetch=None  -> for INSERT/UPDATE (returns the new row id).
    Demonstrates try/except/else/finally for database resource handling.
    """
    conn = get_connection()
    try:
        cursor = conn.execute(sql, params)
    except sqlite3.Error as error:
        conn.rollback()
        raise DatabaseError("Database error: %s" % error) from error
    else:
        if fetch == "all":
            result = [dict(row) for row in cursor.fetchall()]
        elif fetch == "one":
            row = cursor.fetchone()
            result = dict(row) if row else None
        else:
            result = cursor.lastrowid
        conn.commit()
        return result
    finally:
        conn.close()


def init_db():
    """Create the tables (if missing) and the default scholarship settings."""
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT OR IGNORE INTO scholarship_settings "
            "(id, scholarship_type, max_gwa, max_income, required_residency, "
            " academic_weight, financial_weight, updated_at) VALUES (1, ?, ?, ?, ?, ?, ?, ?)",
            (DEFAULT_SETTINGS["scholarship_type"], DEFAULT_SETTINGS["max_gwa"],
             DEFAULT_SETTINGS["max_income"], DEFAULT_SETTINGS["required_residency"],
             DEFAULT_SETTINGS["academic_weight"], DEFAULT_SETTINGS["financial_weight"],
             now_text()))
        conn.commit()
    except sqlite3.Error as error:
        raise DatabaseError("Could not create the database tables: %s" % error) from error
    finally:
        conn.close()


# --------------------------------------------------------------------- users
def create_user(full_name, email, password, role):
    """Save a new user. The password is HASHED - never stored as plain text."""
    if get_user_by_email(email) is not None:
        raise ValueError("That email address is already registered.")
    return run_query(
        "INSERT INTO users (full_name, email, password_hash, role, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (full_name, email, generate_password_hash(password), role, now_text()))


def get_user_by_email(email):
    return run_query("SELECT * FROM users WHERE email = ?", (email.strip().lower(),), fetch="one")


def get_user_by_id(user_id):
    return run_query("SELECT * FROM users WHERE id = ?", (user_id,), fetch="one")


def verify_login(email, password):
    """Return the user dictionary if the email and password are correct, else None."""
    user = get_user_by_email(email)
    if user is not None and check_password_hash(user["password_hash"], password):
        return user
    return None


def admin_exists():
    row = run_query("SELECT COUNT(*) AS total FROM users WHERE role = 'admin'", fetch="one")
    return row["total"] > 0


# ------------------------------------------------------------- applications
def get_application_by_user(user_id):
    return run_query("SELECT * FROM applications WHERE user_id = ?", (user_id,), fetch="one")


def get_application(application_id):
    return run_query("SELECT * FROM applications WHERE id = ?", (application_id,), fetch="one")


def get_all_applications():
    return run_query("SELECT * FROM applications ORDER BY created_at DESC, id DESC", fetch="all")


def save_application(user_id, data):
    """Insert a new application or update the user's existing one."""
    existing = get_application_by_user(user_id)
    values = (data["full_name"], data["email"], data["contact_number"], data["address"],
              data["course"], data["year_level"], data["gwa"], data["annual_income"])
    if existing is None:
        return run_query(
            "INSERT INTO applications (user_id, full_name, email, contact_number, address, "
            "course, year_level, gwa, annual_income, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id,) + values + (now_text(), now_text()))
    run_query(
        "UPDATE applications SET full_name=?, email=?, contact_number=?, address=?, "
        "course=?, year_level=?, gwa=?, annual_income=?, updated_at=? WHERE user_id=?",
        values + (now_text(), user_id))
    return existing["id"]


# ----------------------------------------------------------------- settings
def get_settings():
    row = run_query("SELECT * FROM scholarship_settings WHERE id = 1", fetch="one")
    if row is None:
        return dict(DEFAULT_SETTINGS)
    return row


def save_settings(settings):
    run_query(
        "UPDATE scholarship_settings SET scholarship_type=?, max_gwa=?, max_income=?, "
        "required_residency=?, academic_weight=?, financial_weight=?, updated_at=? WHERE id=1",
        (settings["scholarship_type"], settings["max_gwa"], settings["max_income"],
         settings["required_residency"], settings["academic_weight"],
         settings["financial_weight"], now_text()))


# ------------------------------------------------------ decisions / auditing
def record_decision(application_id, decision, admin_id, admin_name, comments):
    """
    Save the decision AND write the audit log entry in ONE transaction,
    so a decision can never exist without its audit record.
    """
    conn = get_connection()
    try:
        row = conn.execute("SELECT full_name FROM applications WHERE id = ?",
                           (application_id,)).fetchone()
        if row is None:
            raise DatabaseError("That application no longer exists.")
        timestamp = now_text()
        conn.execute(
            "UPDATE applications SET status=?, decision_note=?, updated_at=? WHERE id=?",
            (decision, comments, timestamp, application_id))
        conn.execute(
            "INSERT INTO audit_logs (application_id, applicant_name, decision, admin_id, "
            "admin_name, comments, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (application_id, row["full_name"], decision, admin_id, admin_name, comments, timestamp))
        conn.commit()
    except sqlite3.Error as error:
        conn.rollback()
        raise DatabaseError("Could not save the decision: %s" % error) from error
    finally:
        conn.close()


def get_audit_logs(application_id=None):
    if application_id is None:
        return run_query("SELECT * FROM audit_logs ORDER BY id DESC", fetch="all")
    return run_query("SELECT * FROM audit_logs WHERE application_id = ? ORDER BY id DESC",
                     (application_id,), fetch="all")


# ------------------------------------------------------- pipeline run history
def save_pipeline_run(status, stages, records_in, records_out, duration_ms):
    import json
    return run_query(
        "INSERT INTO pipeline_runs (status, stages_json, records_in, records_out, duration_ms, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (status, json.dumps(stages), records_in, records_out, duration_ms, now_text()))

def get_latest_pipeline_run():
    import json
    row = run_query("SELECT * FROM pipeline_runs ORDER BY id DESC LIMIT 1", fetch="one")
    if row:
        row["stages"] = json.loads(row.pop("stages_json"))
    return row


def delete_application(application_id):
    """Delete an application and its audit rows safely."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM audit_logs WHERE application_id = ?", (application_id,))
        cursor = conn.execute("DELETE FROM applications WHERE id = ?", (application_id,))
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.Error as error:
        conn.rollback()
        raise DatabaseError("Could not delete the application.") from error
    finally:
        conn.close()


def save_processed_results(records):
    """Replace the latest processed screening snapshot in SQLite."""
    import json
    conn = get_connection()
    try:
        conn.execute("DELETE FROM pipeline_results")
        for row in records:
            conn.execute(
                "INSERT INTO pipeline_results (application_id, full_name, eligible, rank_position, "
                "academic_score, financial_score, total_score, reasons_json, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (row.get("id"), row.get("full_name", "Unknown"), int(bool(row.get("eligible"))),
                 row.get("rank"), row.get("academic_score", 0), row.get("financial_score", 0),
                 row.get("total_score", 0), json.dumps(row.get("reasons", [])), now_text()))
        conn.commit()
    except sqlite3.Error as error:
        conn.rollback()
        raise DatabaseError("Could not store processed scholarship results.") from error
    finally:
        conn.close()

def get_processed_results():
    import json
    rows = run_query("SELECT * FROM pipeline_results ORDER BY eligible DESC, rank_position", fetch="all")
    for row in rows:
        row["reasons"] = json.loads(row.pop("reasons_json"))
    return rows
