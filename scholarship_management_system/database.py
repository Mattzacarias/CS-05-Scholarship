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
    role TEXT NOT NULL CHECK (
        role IN ('applicant', 'admin', 'committee')),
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
    workflow_status TEXT NOT NULL DEFAULT 'Submitted',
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

CREATE TABLE IF NOT EXISTS committee_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    application_id INTEGER NOT NULL,
    committee_member_id INTEGER,

    review_cycle INTEGER NOT NULL DEFAULT 1,

    review_status TEXT NOT NULL DEFAULT 'Available'
        CHECK (
            review_status IN (
                'Available',
                'Claimed',
                'In Progress',
                'Submitted',
                'Returned'
            )
        ),

    eligibility_result TEXT,
    recommendation TEXT,
    document_status TEXT,
    remarks TEXT DEFAULT '',

    claimed_at TEXT,
    submitted_at TEXT,
    created_at TEXT NOT NULL,

    FOREIGN KEY (application_id) REFERENCES applications(id),
    FOREIGN KEY (committee_member_id) REFERENCES users(id),

    UNIQUE(application_id, review_cycle)
);

CREATE INDEX IF NOT EXISTS idx_committee_queue
ON committee_reviews(review_status, application_id);

CREATE TABLE IF NOT EXISTS final_decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    application_id INTEGER NOT NULL,
    coordinator_id INTEGER NOT NULL,

    decision TEXT NOT NULL
        CHECK (decision IN ('Approved', 'Rejected', 'Returned')),

    decision_remarks TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,

    FOREIGN KEY (application_id) REFERENCES applications(id),
    FOREIGN KEY (coordinator_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS final_evaluation_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    application_id INTEGER NOT NULL UNIQUE,
    review_id INTEGER NOT NULL,

    decision TEXT NOT NULL
        CHECK (decision IN ('Approved', 'Rejected')),

    snapshot_json TEXT NOT NULL,
    created_at TEXT NOT NULL,

    FOREIGN KEY (application_id)
        REFERENCES applications(id),

    FOREIGN KEY (review_id)
        REFERENCES committee_reviews(id)
);


CREATE TABLE IF NOT EXISTS activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    actor_id INTEGER NOT NULL,
    actor_name TEXT NOT NULL,
    actor_role TEXT NOT NULL,

    action TEXT NOT NULL,

    application_id INTEGER,
    review_id INTEGER,

    description TEXT NOT NULL DEFAULT '',

    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_activity_actor
ON activity_logs(actor_id);

CREATE INDEX IF NOT EXISTS idx_activity_application
ON activity_logs(application_id);

CREATE INDEX IF NOT EXISTS idx_activity_created
ON activity_logs(created_at);

CREATE TABLE IF NOT EXISTS committee_conflicts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    committee_member_id INTEGER NOT NULL,
    applicant_user_id INTEGER NOT NULL,

    reason TEXT NOT NULL,
    created_at TEXT NOT NULL,

    FOREIGN KEY (committee_member_id)
        REFERENCES users(id),

    FOREIGN KEY (applicant_user_id)
        REFERENCES users(id),

    UNIQUE (
        committee_member_id,
        applicant_user_id
    )
);

CREATE TABLE IF NOT EXISTS application_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id INTEGER NOT NULL,
    document_type TEXT NOT NULL CHECK (document_type IN (
        'certificate_registration',
        'certificate_grades',
        'certificate_indigency',
        'proof_family_income',
        'certificate_residency'
    )),
    original_filename TEXT NOT NULL,
    stored_filename TEXT NOT NULL UNIQUE,
    mime_type TEXT NOT NULL,
    file_size INTEGER NOT NULL CHECK (file_size > 0),
    status TEXT NOT NULL DEFAULT 'Pending Review'
        CHECK (status IN ('Pending Review', 'Verified', 'Needs Correction')),
    reviewer_id INTEGER,
    reviewer_remarks TEXT NOT NULL DEFAULT '',
    reviewed_at TEXT,
    uploaded_at TEXT NOT NULL,
    FOREIGN KEY (application_id) REFERENCES applications(id),
    FOREIGN KEY (reviewer_id) REFERENCES users(id),
    UNIQUE (application_id, document_type)
);

CREATE INDEX IF NOT EXISTS idx_application_documents_application
ON application_documents(application_id);
"""

DEFAULT_SETTINGS = {
    "scholarship_type": "standard",
    "max_gwa": 2.0,
    "max_income": 250000.0,
    "required_residency": "Pangasinan",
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


def migrate_database(conn):
    """
    Safely update the existing database schema.
    Preserves existing users and application records.
    """

    # 1. Allow the committee role in the existing users table.
    users_schema = conn.execute(
        "SELECT sql FROM sqlite_master "
        "WHERE type='table' AND name='users'"
    ).fetchone()

    if users_schema and "'committee'" not in users_schema["sql"]:
        conn.commit()
        conn.execute("PRAGMA foreign_keys = OFF")

        try:
            conn.execute("BEGIN IMMEDIATE")

            conn.execute("""
                CREATE TABLE users_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (
                        role IN ('applicant', 'admin', 'committee')
                    ),
                    created_at TEXT NOT NULL
                )
            """)

            conn.execute("""
                INSERT INTO users_new (
                    id, full_name, email, password_hash, role, created_at
                )
                SELECT
                    id, full_name, email, password_hash, role, created_at
                FROM users
            """)

            conn.execute("DROP TABLE users")
            conn.execute("ALTER TABLE users_new RENAME TO users")

            conn.commit()

        except sqlite3.Error:
            conn.rollback()
            raise

        finally:
            conn.execute("PRAGMA foreign_keys = ON")

    # 2. Add workflow_status to existing applications.
    columns = conn.execute(
        "PRAGMA table_info(applications)"
    ).fetchall()

    existing_columns = [column["name"] for column in columns]

    if "workflow_status" not in existing_columns:
        conn.execute("""
            ALTER TABLE applications
            ADD COLUMN workflow_status TEXT NOT NULL
            DEFAULT 'Submitted'
        """)

        # Preserve old application statuses while initializing
        # their new workflow statuses.
        conn.execute("""
            UPDATE applications
            SET workflow_status =
                CASE
                    WHEN status = 'Approved' THEN 'Approved'
                    WHEN status = 'Rejected' THEN 'Rejected'
                    WHEN status = 'For Review'
                        THEN 'Under Committee Review'
                    ELSE 'Submitted'
                END
        """)

    conn.commit()



def init_db():
    """Create tables and safely migrate existing database."""

    conn = get_connection()

    try:
        conn.executescript(SCHEMA)

        # Apply database changes to existing installations.
        migrate_database(conn)

        conn.execute(
            "INSERT OR IGNORE INTO scholarship_settings "
            "(id, scholarship_type, max_gwa, max_income, required_residency, "
            " academic_weight, financial_weight, updated_at) "
            "VALUES (1, ?, ?, ?, ?, ?, ?, ?)",
            (
                DEFAULT_SETTINGS["scholarship_type"],
                DEFAULT_SETTINGS["max_gwa"],
                DEFAULT_SETTINGS["max_income"],
                DEFAULT_SETTINGS["required_residency"],
                DEFAULT_SETTINGS["academic_weight"],
                DEFAULT_SETTINGS["financial_weight"],
                now_text()
            )
        )

        conn.commit()

    except sqlite3.Error as error:
        conn.rollback()
        raise DatabaseError(
            "Could not create or migrate database: %s" % error
        ) from error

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



def save_application(user_id, data, actor_id=None):
    """Save an application only while it is editable."""

    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute("""
            SELECT *
            FROM applications
            WHERE user_id = ?
        """, (user_id,)).fetchone()

        values = (
            data["full_name"],
            data["email"],
            data["contact_number"],
            data["address"],
            data["course"],
            data["year_level"],
            data["gwa"],
            data["annual_income"]
        )

        timestamp = now_text()

        if existing is None:

            cursor = conn.execute("""
                INSERT INTO applications (
                    user_id,
                    full_name,
                    email,
                    contact_number,
                    address,
                    course,
                    year_level,
                    gwa,
                    annual_income,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (user_id,) + values + (
                timestamp,
                timestamp
            ))

            application_id = cursor.lastrowid
            conn.execute("""
                INSERT INTO committee_reviews (application_id, review_cycle, review_status, created_at)
                VALUES (?, 1, 'Available', ?)
            """, (application_id, timestamp))

        else:

            if (
                existing["workflow_status"] != "Submitted"
                or existing["status"] not in (
                    "Pending", "For Review"
                )
            ):
                raise ValueError(
                    "This application can no longer be edited."
                )

            previous_review = conn.execute("""
                SELECT id
                FROM committee_reviews
                WHERE application_id = ?
                AND submitted_at IS NOT NULL
            """, (existing["id"],)).fetchone()

            if previous_review is not None:
                raise ValueError(
                    "This application has already been evaluated."
                )

            conn.execute("""
                UPDATE applications
                SET full_name = ?,
                    email = ?,
                    contact_number = ?,
                    address = ?,
                    course = ?,
                    year_level = ?,
                    gwa = ?,
                    annual_income = ?,
                    updated_at = ?
                WHERE user_id = ?
            """, values + (timestamp, user_id))

            application_id = existing["id"]

        record_activity(
            conn,
            user_id if actor_id is None else actor_id,
            "Application Submitted" if existing is None else "Application Updated",
            application_id=application_id,
            description="Scholarship application saved."
        )

        conn.commit()
        return application_id

    except sqlite3.Error as error:
        conn.rollback()

        raise DatabaseError(
            "Could not save the application."
        ) from error

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()



# ------------------------------------------------------ application documents
def get_application_documents(application_id):
    """Return supporting document metadata, never the private file bytes."""
    return run_query(
        "SELECT * FROM application_documents WHERE application_id = ? ORDER BY id",
        (application_id,), fetch="all"
    )


def get_application_document(document_id):
    return run_query(
        "SELECT * FROM application_documents WHERE id = ?",
        (document_id,), fetch="one"
    )


def upsert_application_document(
    application_id, document_type, original_filename, stored_filename,
    mime_type, file_size, actor_id
):
    """Save a new upload or replace an existing document and reset its review."""
    if document_type not in (
        "certificate_registration", "certificate_grades",
        "certificate_indigency", "proof_family_income",
        "certificate_residency"
    ):
        raise ValueError("Invalid supporting document type.")

    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        application = conn.execute(
            "SELECT id FROM applications WHERE id = ?",
            (application_id,)
        ).fetchone()
        if application is None:
            raise ValueError("Application not found.")

        existing = conn.execute(
            "SELECT stored_filename FROM application_documents "
            "WHERE application_id = ? AND document_type = ?",
            (application_id, document_type)
        ).fetchone()
        old_filename = existing["stored_filename"] if existing else None
        timestamp = now_text()

        conn.execute("""
            INSERT INTO application_documents (
                application_id, document_type, original_filename,
                stored_filename, mime_type, file_size, status,
                reviewer_id, reviewer_remarks, reviewed_at, uploaded_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'Pending Review', NULL, '', NULL, ?)
            ON CONFLICT(application_id, document_type) DO UPDATE SET
                original_filename = excluded.original_filename,
                stored_filename = excluded.stored_filename,
                mime_type = excluded.mime_type,
                file_size = excluded.file_size,
                status = 'Pending Review',
                reviewer_id = NULL,
                reviewer_remarks = '',
                reviewed_at = NULL,
                uploaded_at = excluded.uploaded_at
        """, (
            application_id, document_type, original_filename, stored_filename,
            mime_type, file_size, timestamp
        ))
        record_activity(
            conn, actor_id, "Application Document Uploaded",
            application_id=application_id,
            description=f"Uploaded or replaced supporting document: {document_type}."
        )
        conn.commit()
        return old_filename
    except sqlite3.Error as error:
        conn.rollback()
        raise DatabaseError("Could not save the supporting document.") from error
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_application_document_review(
    document_id, review_id, reviewer_id, status, remarks=""
):
    """Allow only the assigned committee member to verify a document."""
    valid_statuses = ("Pending Review", "Verified", "Needs Correction")
    if status not in valid_statuses:
        raise ValueError("Invalid document verification status.")
    remarks = (remarks or "").strip()
    if status == "Needs Correction" and not remarks:
        raise ValueError("Add a remark explaining what must be corrected.")

    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("""
            SELECT d.id, d.application_id
            FROM application_documents d
            JOIN committee_reviews cr ON cr.application_id = d.application_id
            JOIN users u ON u.id = cr.committee_member_id
            WHERE d.id = ? AND cr.id = ?
              AND cr.committee_member_id = ?
              AND u.role = 'committee'
              AND cr.review_status IN ('Claimed', 'In Progress')
              AND cr.review_status != 'Returned'
        """, (document_id, review_id, reviewer_id)).fetchone()
        if row is None:
            raise ValueError("This document is not part of your assigned review.")

        timestamp = now_text()
        conn.execute("""
            UPDATE application_documents
            SET status = ?, reviewer_id = ?, reviewer_remarks = ?, reviewed_at = ?
            WHERE id = ?
        """, (status, reviewer_id, remarks, timestamp, document_id))
        record_activity(
            conn, reviewer_id, "Supporting Document Reviewed",
            application_id=row["application_id"], review_id=review_id,
            description=f"Document {document_id} marked {status}."
        )
        conn.commit()
        return True
    except sqlite3.Error as error:
        conn.rollback()
        raise DatabaseError("Could not update document verification.") from error
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def committee_can_access_documents(application_id, committee_member_id):
    row = run_query("""
        SELECT 1 AS allowed
        FROM committee_reviews cr
        JOIN applications a ON a.id = cr.application_id
        WHERE cr.application_id = ? AND cr.committee_member_id = ?
          AND cr.review_status IN ('Claimed', 'In Progress')
          AND a.workflow_status = 'Under Committee Review'
        LIMIT 1
    """, (application_id, committee_member_id), fetch="one")
    return row is not None


# ----------------------------------------------------------------- settings
def get_settings():
    row = run_query("SELECT * FROM scholarship_settings WHERE id = 1", fetch="one")
    if row is None:
        return dict(DEFAULT_SETTINGS)
    return row


def save_settings(settings, actor_id=None):
    """Update criteria and log the authenticated coordinator, if provided."""
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "UPDATE scholarship_settings SET scholarship_type=?, max_gwa=?, max_income=?, "
            "required_residency=?, academic_weight=?, financial_weight=?, updated_at=? WHERE id=1",
            (settings["scholarship_type"], settings["max_gwa"], settings["max_income"],
             settings["required_residency"], settings["academic_weight"],
             settings["financial_weight"], now_text()))
        if actor_id is not None:
            record_activity(
                conn, actor_id, "Scholarship Settings Updated",
                description="Scholarship eligibility criteria and scoring weights saved."
            )
        conn.commit()
    except sqlite3.Error as error:
        conn.rollback()
        raise DatabaseError("Could not save scholarship settings.") from error
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ------------------------------------------------------ decisions / auditing

def record_decision(
    application_id,
    decision,
    admin_id,
    admin_name,
    comments,
    expected_review_id=None
):
    """Save a coordinator decision and its audit trail."""

    import json
    import scoring

    from models import Applicant, get_criteria

    valid_decisions = (
        "Approved",
        "Rejected",
        "Returned"
    )

    if decision not in valid_decisions:
        raise ValueError("Invalid coordinator decision.")

    comments = comments.strip()

    if not comments:
        raise ValueError("Decision remarks are required.")

    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        # 1. Verify coordinator authorization.
        coordinator = conn.execute("""
            SELECT id, full_name
            FROM users
            WHERE id = ?
            AND role = 'admin'
        """, (admin_id,)).fetchone()

        if coordinator is None:
            raise ValueError(
                "Only the Scholarship Coordinator "
                "can make final decisions."
            )

        # 2. Retrieve the application.
        application = conn.execute("""
            SELECT *
            FROM applications
            WHERE id = ?
        """, (application_id,)).fetchone()

        if application is None:
            raise ValueError("Application not found.")

        # 3. Prevent bypassing committee evaluation.
        if (
            application["workflow_status"]
            != "Awaiting Coordinator Decision"
            or application["status"] != "For Review"
        ):
            raise ValueError(
                "This application is not awaiting "
                "a coordinator decision."
            )

        # 4. Retrieve the latest review cycle.
        review = conn.execute("""
            SELECT *
            FROM committee_reviews
            WHERE application_id = ?
            ORDER BY review_cycle DESC
            LIMIT 1
        """, (application_id,)).fetchone()

        if (
            review is None
            or review["review_status"] != "Submitted"
            or review["submitted_at"] is None
            or review["committee_member_id"] is None
        ):
            raise ValueError(
                "A completed committee evaluation is required."
            )

        # Prevent decisions using outdated review forms.
        if (
            expected_review_id is not None
            and review["id"] != expected_review_id
        ):
            raise ValueError(
                "This review cycle has changed. "
                "Please reopen the latest evaluation."
            )

        # A conflict declared after submission must trigger independent re-evaluation.
        if decision != "Returned" and has_review_conflict(
            conn, application_id, review["committee_member_id"]
        ):
            raise ValueError("Conflict of interest detected. Return for independent re-evaluation.")

               # 5. Evaluate and preserve the final eligibility result.

        snapshot = None

        if decision in ("Approved", "Rejected"):

            # Approval requires complete and verified documents.
            if (
                decision == "Approved"
                and review["document_status"] != "Complete"
            ):
                raise ValueError(
                    "The application cannot be approved "
                    "until all required documents are "
                    "complete and verified."
                )

            settings = conn.execute("""
                SELECT *
                FROM scholarship_settings
                WHERE id = 1
            """).fetchone()

            settings_used = (
                dict(settings)
                if settings
                else dict(DEFAULT_SETTINGS)
            )

            criteria = get_criteria(settings_used)

            applicant = Applicant.from_dict(
                dict(application)
            )

            evaluation = scoring.evaluate_application(
                applicant,
                criteria
            )

            # Prevent approval of ineligible applications.
            if (
                decision == "Approved"
                and not evaluation["eligible"]
            ):
                raise ValueError(
                    "This applicant does not meet "
                    "the scholarship requirements: "
                    + "; ".join(evaluation["reasons"])
                )

            # Preserve eligibility at the time of final decision.
            snapshot = {
                "eligible": evaluation["eligible"],
                "reasons": evaluation["reasons"],
                "academic_score": evaluation["academic_score"],
                "financial_score": evaluation["financial_score"],
                "total_score": evaluation["total_score"],
                "criteria": criteria.to_dict(),
                "configured_settings": settings_used,
                "document_status": review["document_status"],
                "committee_recommendation": review["recommendation"]
            }

        timestamp = now_text()

        # 6. Handle coordinator return (Option B).
        if decision == "Returned":

            # Preserve the previous committee evaluation.
            conn.execute("""
                UPDATE committee_reviews
                SET review_status = 'Returned'
                WHERE id = ?
            """, (review["id"],))

            # Create another review cycle.
            conn.execute("""
                INSERT INTO committee_reviews (
                    application_id,
                    review_cycle,
                    review_status,
                    created_at
                )
                VALUES (?, ?, 'Available', ?)
            """, (
                application_id,
                review["review_cycle"] + 1,
                timestamp
            ))

            # Return to the shared committee queue.
            conn.execute("""
                UPDATE applications
                SET status = 'For Review',
                    workflow_status = 'Submitted',
                    decision_note = ?,
                    updated_at = ?
                WHERE id = ?
            """, (
                comments,
                timestamp,
                application_id
            ))

        else:

            # 7. Save final approval or rejection.
            conn.execute("""
                INSERT INTO final_evaluation_snapshots (
                    application_id,
                    review_id,
                    decision,
                    snapshot_json,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                application_id,
                review["id"],
                decision,
                json.dumps(snapshot),
                timestamp
            ))

            conn.execute("""
                UPDATE applications
                SET status = ?,
                    workflow_status = ?,
                    decision_note = ?,
                    updated_at = ?
                WHERE id = ?
            """, (
                decision,
                decision,
                comments,
                timestamp,
                application_id
            ))

        # 8. Save coordinator decision history.
        conn.execute("""
            INSERT INTO final_decisions (
                application_id,
                coordinator_id,
                decision,
                decision_remarks,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            application_id,
            admin_id,
            decision,
            comments,
            timestamp
        ))

        # 9. Save the existing audit trail record.
        conn.execute("""
            INSERT INTO audit_logs (
                application_id,
                applicant_name,
                decision,
                admin_id,
                admin_name,
                comments,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            application_id,
            application["full_name"],
            decision,
            admin_id,
            coordinator["full_name"],
            comments,
            timestamp
        ))

        # All changes must succeed together.
        record_activity(
            conn, admin_id, "Application " + decision,
            description="Coordinator decision recorded.",
            application_id=application_id,
            review_id=review["id"]
        )

        conn.commit()

        return True

    except sqlite3.Error as error:
        conn.rollback()

        raise DatabaseError(
            "Could not save the coordinator decision."
        ) from error

    except Exception:
        conn.rollback()
        raise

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
    """Protect scholarship records and audit history."""

    raise ValueError(
        "Permanent deletion is disabled to preserve "
        "application records and audit history."
    )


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


# =====================================================
# COMMITTEE REVIEW SERVICES
# =====================================================

def initialize_committee_queue():
    """Add existing unreviewed applications to the shared queue."""

    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        # Correct applications without an assigned reviewer.
        conn.execute("""
            UPDATE applications
            SET workflow_status = 'Submitted'
            WHERE status IN ('Pending', 'For Review')
            AND workflow_status = 'Under Committee Review'
            AND NOT EXISTS (
                SELECT 1
                FROM committee_reviews
                WHERE committee_reviews.application_id = applications.id
            )
        """)

        # Create the first review cycle.
        conn.execute("""
            INSERT INTO committee_reviews (
                application_id,
                review_cycle,
                review_status,
                created_at
            )
            SELECT
                a.id,
                1,
                'Available',
                ?
            FROM applications a
            WHERE a.workflow_status = 'Submitted'
            AND a.status IN ('Pending', 'For Review')
            AND NOT EXISTS (
                SELECT 1
                FROM committee_reviews cr
                WHERE cr.application_id = a.id
            )
        """, (now_text(),))

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_committee_queue(committee_member_id=None):
    """Return all applications available for committee review."""

    return run_query("""
        SELECT
            cr.id AS review_id,
            cr.review_cycle,
            cr.review_status,
            a.id AS application_id,
            a.full_name,
            a.course,
            a.year_level,
            a.gwa,
            a.annual_income,
            a.created_at
        FROM committee_reviews cr
        JOIN applications a
            ON cr.application_id = a.id
        WHERE cr.review_status = 'Available'
        AND cr.committee_member_id IS NULL
        AND a.status IN ('Pending', 'For Review')
        AND a.workflow_status = 'Submitted'
        AND (? IS NULL OR (
            a.user_id <> ? AND NOT EXISTS (
                SELECT 1 FROM committee_conflicts cf
                WHERE cf.applicant_user_id = a.user_id AND cf.committee_member_id = ?
            )
        ))
        ORDER BY a.created_at ASC
    """, (committee_member_id, committee_member_id, committee_member_id), fetch="all")


def get_my_active_reviews(committee_member_id):
    """Return applications claimed by the current committee member."""

    return run_query("""
        SELECT
            cr.id AS review_id,
            cr.review_cycle,
            cr.review_status,
            cr.claimed_at,
            a.id AS application_id,
            a.full_name,
            a.course,
            a.year_level,
            a.gwa,
            a.annual_income
        FROM committee_reviews cr
        JOIN applications a
            ON cr.application_id = a.id
        WHERE cr.committee_member_id = ?
        AND cr.review_status IN ('Claimed', 'In Progress')
        AND a.workflow_status = 'Under Committee Review'
        ORDER BY cr.claimed_at DESC
    """, (committee_member_id,), fetch="all")


def get_my_completed_reviews(committee_member_id):
    """Return the committee member's submitted evaluations."""

    return run_query("""
        SELECT
            cr.id AS review_id,
            cr.review_cycle,
            cr.recommendation,
            cr.remarks,
            cr.submitted_at,
            a.id AS application_id,
            a.full_name
        FROM committee_reviews cr
        JOIN applications a
            ON cr.application_id = a.id
        WHERE cr.committee_member_id = ?
        AND cr.review_status IN ('Submitted', 'Returned')
        AND cr.submitted_at IS NOT NULL
        ORDER BY cr.submitted_at DESC
    """, (committee_member_id,), fetch="all")


def claim_application(review_id, committee_member_id):
    """Allow only one committee member to claim a review."""

    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        # Verify that the user is a committee member.
        member = conn.execute("""
            SELECT id
            FROM users
            WHERE id = ? AND role = 'committee'
        """, (committee_member_id,)).fetchone()

        if member is None:
            conn.rollback()
            return False

        # Find an available review.
        review = conn.execute("""
            SELECT cr.application_id
            FROM committee_reviews cr
            JOIN applications a
                ON a.id = cr.application_id
            WHERE cr.id = ?
            AND cr.review_status = 'Available'
            AND cr.committee_member_id IS NULL
            AND a.workflow_status = 'Submitted'
            AND a.status IN ('Pending', 'For Review')
        """, (review_id,)).fetchone()

        if review is None:
            conn.rollback()
            return False

        # Prevent conflict-of-interest claims.
        if has_review_conflict(
            conn,
            review["application_id"],
            committee_member_id
        ):
            conn.rollback()
            return False

        # Claim the application.
        cursor = conn.execute("""
            UPDATE committee_reviews
            SET committee_member_id = ?,
                review_status = 'Claimed',
                claimed_at = ?
            WHERE id = ?
            AND review_status = 'Available'
            AND committee_member_id IS NULL
        """, (
            committee_member_id,
            now_text(),
            review_id
        ))

        if cursor.rowcount != 1:
            conn.rollback()
            return False

        # Update the application workflow.
        cursor = conn.execute("""
            UPDATE applications
            SET workflow_status = 'Under Committee Review',
                status = 'For Review',
                updated_at = ?
            WHERE id = ?
            AND workflow_status = 'Submitted'
            AND status IN ('Pending', 'For Review')
        """, (
            now_text(),
            review["application_id"]
        ))

        if cursor.rowcount != 1:
            conn.rollback()
            return False

        record_activity(
            conn, committee_member_id, "Application Claimed",
            description='Committee member claimed the review.',
            application_id=review["application_id"],
            review_id=review_id
        )

        conn.commit()
        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_assigned_review(review_id, committee_member_id):
    """Retrieve an application assigned to the current reviewer."""

    return run_query("""
        SELECT
            a.*,
            cr.id AS review_id,
            cr.review_cycle,
            cr.review_status,
            cr.committee_member_id,
            cr.claimed_at,
            cr.eligibility_result,
            cr.recommendation,
            cr.document_status,
            cr.remarks
        FROM committee_reviews cr
        JOIN applications a
            ON cr.application_id = a.id
        WHERE cr.id = ?
        AND cr.committee_member_id = ?
        AND cr.review_status IN ('Claimed', 'In Progress')
        AND a.workflow_status = 'Under Committee Review'
        AND a.status IN ('Pending', 'For Review')

        AND a.user_id <> cr.committee_member_id

        AND NOT EXISTS (
            SELECT 1
            FROM committee_conflicts cf
            WHERE cf.applicant_user_id = a.user_id
            AND cf.committee_member_id =
                cr.committee_member_id
        )
    """, (
        review_id,
        committee_member_id
    ), fetch="one")


def release_committee_review(review_id, committee_member_id):
    """Release an unfinished review back to the shared queue."""

    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        review = conn.execute("""
            SELECT cr.application_id
            FROM committee_reviews cr
            JOIN applications a
                ON cr.application_id = a.id
            JOIN users u
                ON cr.committee_member_id = u.id
            WHERE cr.id = ?
            AND cr.committee_member_id = ?
            AND u.role = 'committee'
            AND cr.review_status IN ('Claimed', 'In Progress')
            AND a.workflow_status = 'Under Committee Review'
            AND a.status IN ('Pending', 'For Review')
        """, (
            review_id,
            committee_member_id
        )).fetchone()

        if review is None:
            conn.rollback()
            return False

        conn.execute("""
            UPDATE committee_reviews
            SET committee_member_id = NULL,
                review_status = 'Available',
                claimed_at = NULL,
                eligibility_result = NULL,
                recommendation = NULL,
                document_status = NULL,
                remarks = '',
                submitted_at = NULL
            WHERE id = ?
        """, (review_id,))

        conn.execute("""
            UPDATE applications
            SET workflow_status = 'Submitted',
                updated_at = ?
            WHERE id = ?
        """, (
            now_text(),
            review["application_id"]
        ))

        record_activity(
            conn, committee_member_id, "Application Released",
            description='Unfinished review released to the shared queue.',
            application_id=review["application_id"],
            review_id=review_id
        )

        conn.commit()
        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def submit_committee_review(
    review_id,
    committee_member_id,
    recommendation,
    document_status,
    remarks
):
    """Submit a committee evaluation to the coordinator."""

    from models import Applicant, get_criteria

    valid_recommendations = (
        "Recommend Approval",
        "Recommend Rejection"
    )

    valid_documents = (
        "Complete",
        "Incomplete",
        "Not Verified"
    )

    if recommendation not in valid_recommendations:
        raise ValueError("Invalid recommendation.")

    if document_status not in valid_documents:
        raise ValueError("Invalid document status.")

    remarks = remarks.strip()

    if not remarks:
        raise ValueError("Evaluation remarks are required.")

    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        review = conn.execute("""
            SELECT a.*
            FROM committee_reviews cr
            JOIN applications a
                ON cr.application_id = a.id
            JOIN users u
                ON cr.committee_member_id = u.id
            WHERE cr.id = ?
            AND cr.committee_member_id = ?
            AND u.role = 'committee'
            AND cr.review_status IN ('Claimed', 'In Progress')
            AND a.workflow_status = 'Under Committee Review'
            AND a.status IN ('Pending', 'For Review')
        """, (
            review_id,
            committee_member_id
        )).fetchone()

        if review is None:
            raise ValueError(
                "Review is unavailable or not assigned to you."
            )

        # Prevent conflicted reviewers from submitting.
        if has_review_conflict(
            conn,
            review["id"],
            committee_member_id
        ):
            raise ValueError(
                "Conflict of interest detected. "
                "Another committee member must "
                "evaluate this application."
            )

        settings = conn.execute("""
            SELECT *
            FROM scholarship_settings
            WHERE id = 1
        """).fetchone()

        criteria = get_criteria(
            dict(settings) if settings else DEFAULT_SETTINGS
        )

        applicant = Applicant.from_dict(dict(review))

        eligible, reasons = criteria.check_eligibility(
            applicant
        )

        eligibility_result = (
            "Qualified" if eligible else "Not Qualified"
        )

        if recommendation == "Recommend Approval" and not eligible:
            raise ValueError(
                "An ineligible applicant cannot be "
                "recommended for approval."
            )

        if (
    recommendation == "Recommend Approval"
    and document_status != "Complete"
):
            raise ValueError(
        "All required documents must be complete "
        "and verified before recommending approval."
    )

        timestamp = now_text()

        conn.execute("""
            UPDATE committee_reviews
            SET eligibility_result = ?,
                recommendation = ?,
                document_status = ?,
                remarks = ?,
                review_status = 'Submitted',
                submitted_at = ?
            WHERE id = ?
        """, (
            eligibility_result,
            recommendation,
            document_status,
            remarks,
            timestamp,
            review_id
        ))

        conn.execute("""
            UPDATE applications
            SET workflow_status = 'Awaiting Coordinator Decision',
                status = 'For Review',
                updated_at = ?
            WHERE id = ?
        """, (
            timestamp,
            review["id"]
        ))

        record_activity(
            conn, committee_member_id, "Evaluation Submitted",
            description=f"Recommendation: {recommendation}; eligibility: {eligibility_result}; documents: {document_status}.",
            application_id=review["id"],
            review_id=review_id
        )

        conn.commit()
        return True

    except sqlite3.Error as error:
        conn.rollback()

        raise DatabaseError(
            "Could not submit the committee review."
        ) from error

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# =====================================================
# SCHOLARSHIP COORDINATOR SERVICES
# =====================================================

def get_coordinator_queue():
    """Get applications awaiting a final decision."""

    return run_query("""
        SELECT
            a.*,
            cr.id AS review_id,
            cr.review_cycle,
            cr.eligibility_result,
            cr.recommendation,
            cr.document_status,
            cr.remarks,
            cr.submitted_at,
            u.full_name AS committee_member_name
        FROM applications a

        JOIN committee_reviews cr
            ON a.id = cr.application_id

        JOIN users u
            ON cr.committee_member_id = u.id

        WHERE a.workflow_status = 'Awaiting Coordinator Decision'
        AND a.status = 'For Review'
        AND cr.review_status = 'Submitted'

        AND cr.review_cycle = (
            SELECT MAX(review_cycle)
            FROM committee_reviews
            WHERE application_id = a.id
        )

        ORDER BY cr.submitted_at ASC

    """, fetch="all")


def get_application_review_history(application_id):
    """Retrieve all committee review cycles."""

    return run_query("""
        SELECT
            cr.*,
            u.full_name AS committee_member_name
        FROM committee_reviews cr

        LEFT JOIN users u
            ON cr.committee_member_id = u.id

        WHERE cr.application_id = ?

        ORDER BY cr.review_cycle DESC

    """, (application_id,), fetch="all")


def get_final_decision_history(application_id):
    """Retrieve previous coordinator decisions."""

    return run_query("""
        SELECT
            fd.*,
            u.full_name AS coordinator_name
        FROM final_decisions fd

        JOIN users u
            ON fd.coordinator_id = u.id

        WHERE fd.application_id = ?

        ORDER BY fd.id DESC

    """, (application_id,), fetch="all")


# =====================================================
# APPLICANT TRACKING SERVICES
# =====================================================

def get_applicant_progress(user_id):
    """Return the current progress of the user's application."""

    application = get_application_by_user(user_id)

    if application is None:
        return None

    latest_review = run_query("""
        SELECT review_cycle, review_status
        FROM committee_reviews
        WHERE application_id = ?
        ORDER BY review_cycle DESC
        LIMIT 1
    """, (application["id"],), fetch="one")

    cycle = (
        latest_review["review_cycle"]
        if latest_review else 1
    )

    workflow = application["workflow_status"]

    display_status = workflow

    if (
        cycle > 1
        and workflow in (
            "Submitted",
            "Under Committee Review"
        )
    ):
        display_status = "Under Re-evaluation"

    messages = {

        "Submitted":
            "Your application has been submitted "
            "and is waiting for committee evaluation.",

        "Under Committee Review":
            "A committee member is currently "
            "evaluating your application.",

        "Awaiting Coordinator Decision":
            "Your application has been forwarded "
            "to the Scholarship Coordinator.",

        "Under Re-evaluation":
            "Your application requires additional "
            "verification by the committee.",

        "Approved":
            "Congratulations! Your scholarship "
            "application has been approved.",

        "Rejected":
            "Your scholarship application "
            "has not been approved."
    }

    previous_evaluation = run_query("""
        SELECT id
        FROM committee_reviews
        WHERE application_id = ?
        AND submitted_at IS NOT NULL
        LIMIT 1
    """, (application["id"],), fetch="one")

    can_edit = (
        workflow == "Submitted"
        and application["status"] in (
            "Pending", "For Review"
        )
        and previous_evaluation is None
        and cycle == 1
    )

    return {
        "application_id": application["id"],
        "workflow_status": workflow,
        "display_status": display_status,
        "review_cycle": cycle,
        "message": messages.get(
            display_status,
            "Your application status is being updated."
        ),
        "can_edit": can_edit,
        "created_at": application["created_at"],
        "updated_at": application["updated_at"]
    }


# =====================================================
# CENTRALIZED ACTIVITY LOGGING SERVICES
# =====================================================

def record_activity(
    conn,
    actor_id,
    action,
    description="",
    application_id=None,
    review_id=None
):
    """Record an activity using the existing transaction."""

    actor = conn.execute("""
        SELECT id, full_name, role
        FROM users
        WHERE id = ?
    """, (actor_id,)).fetchone()

    if actor is None:
        raise ValueError("Activity actor not found.")

    conn.execute("""
        INSERT INTO activity_logs (
            actor_id,
            actor_name,
            actor_role,
            action,
            application_id,
            review_id,
            description,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        actor["id"],
        actor["full_name"],
        actor["role"],
        action,
        application_id,
        review_id,
        description,
        now_text()
    ))


def get_activity_logs(role=None, limit=200):
    """Retrieve recent system activities."""

    limit = max(1, min(int(limit), 1000))

    sql = """
        SELECT *
        FROM activity_logs
    """

    params = []

    if role is not None:
        sql += " WHERE actor_role = ?"
        params.append(role)

    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    return run_query(
        sql,
        tuple(params),
        fetch="all"
    )


def get_activity_stats():
    """Count logged activities by user role."""

    rows = run_query("""
        SELECT actor_role, COUNT(*) AS total
        FROM activity_logs
        GROUP BY actor_role
    """, fetch="all")

    stats = {
        "applicant": 0,
        "committee": 0,
        "admin": 0,
        "total": 0
    }

    for row in rows:

        stats[row["actor_role"]] = row["total"]

        stats["total"] += row["total"]

    return stats

def log_session_activity(actor_id, action):
    """Log a successful authentication event in a separate transaction."""
    if action not in ("Login", "Logout"):
        raise ValueError("Invalid session activity.")
    conn = get_connection()
    try:
        record_activity(conn, actor_id, action)
        conn.commit()
    except sqlite3.Error as error:
        conn.rollback()
        raise DatabaseError("Could not save session activity.") from error
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# =====================================================
# CONFLICT-OF-INTEREST SERVICES
# =====================================================


def register_committee_conflict(
    committee_member_id,
    applicant_user_id,
    reason,
    actor_id=None
):
    """Register a known conflict and record the responsible actor."""

    reason = reason.strip()

    if not reason:
        raise ValueError("Conflict reason is required.")

    if len(reason) > 500:
        raise ValueError("Conflict reason must not exceed 500 characters.")

    conn = get_connection()

    try:

        conn.execute("BEGIN IMMEDIATE")

        if actor_id is not None:

            actor = conn.execute("""
                SELECT id FROM users
                WHERE id = ? AND role = 'admin'
            """, (actor_id,)).fetchone()

            if actor is None:
                raise ValueError(
                    "Only the Scholarship Coordinator "
                    "can register conflicts."
                )

        committee = conn.execute("""
            SELECT id FROM users
            WHERE id = ? AND role = 'committee'
        """, (committee_member_id,)).fetchone()

        applicant = conn.execute("""
            SELECT id FROM users
            WHERE id = ? AND role = 'applicant'
        """, (applicant_user_id,)).fetchone()

        if committee is None:
            raise ValueError("Invalid committee account.")

        if applicant is None:
            raise ValueError("Invalid applicant account.")

        cursor = conn.execute("""
            INSERT OR IGNORE INTO committee_conflicts (
                committee_member_id,
                applicant_user_id,
                reason,
                created_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            committee_member_id,
            applicant_user_id,
            reason,
            now_text()
        ))

        if cursor.rowcount == 0:

            conn.rollback()

            return 0

        if actor_id is not None:

            application = conn.execute("""
                SELECT id FROM applications
                WHERE user_id = ?
            """, (applicant_user_id,)).fetchone()

            record_activity(
                conn,
                actor_id,
                "Conflict of Interest Registered",
                description=(
                    f"Conflict registered between committee "
                    f"account #{committee_member_id} and "
                    f"applicant account #{applicant_user_id}."
                ),
                application_id=(
                    application["id"] if application else None
                )
            )

        conn.commit()

        return cursor.lastrowid

    except sqlite3.Error as error:

        conn.rollback()

        raise DatabaseError(
            "Could not register the conflict."
        ) from error

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()



def has_review_conflict(
    conn,
    application_id,
    committee_member_id
):
    """Check whether a reviewer has a known conflict."""

    row = conn.execute("""
        SELECT a.id
        FROM applications a
        WHERE a.id = ?
        AND (
            a.user_id = ?
            OR EXISTS (
                SELECT 1
                FROM committee_conflicts cf
                WHERE cf.applicant_user_id = a.user_id
                AND cf.committee_member_id = ?
            )
        )
    """, (
        application_id,
        committee_member_id,
        committee_member_id
    )).fetchone()

    return row is not None


# =====================================================
# FINALIZED APPLICATION EVALUATION SERVICES
# =====================================================

def get_final_evaluation_snapshot(application_id):
    """Retrieve the permanent final evaluation of an application."""

    import json

    row = run_query("""
        SELECT *
        FROM final_evaluation_snapshots
        WHERE application_id = ?
    """, (application_id,), fetch="one")

    if row is None:
        return None

    snapshot = json.loads(row["snapshot_json"])

    snapshot["application_id"] = row["application_id"]
    snapshot["review_id"] = row["review_id"]
    snapshot["decision"] = row["decision"]
    snapshot["created_at"] = row["created_at"]

    return snapshot



def get_conflict_committee_members():
    """Retrieve committee accounts for conflict registration."""

    return run_query("""
        SELECT id, full_name, email
        FROM users
        WHERE role = 'committee'
        ORDER BY full_name, id
    """, fetch="all")


def get_conflict_applicants():
    """Retrieve applicant accounts for conflict registration."""

    return run_query("""
        SELECT id, full_name, email
        FROM users
        WHERE role = 'applicant'
        ORDER BY full_name, id
    """, fetch="all")


def get_registered_conflicts():
    """Retrieve registered conflicts and associated accounts."""

    return run_query("""
        SELECT
            cf.id,
            cf.reason,
            cf.created_at,
            cf.committee_member_id,
            cf.applicant_user_id,
            member.full_name AS committee_name,
            applicant.full_name AS applicant_name,
            a.id AS application_id,
            a.workflow_status
        FROM committee_conflicts cf

        JOIN users member
            ON cf.committee_member_id = member.id

        JOIN users applicant
            ON cf.applicant_user_id = applicant.id

        LEFT JOIN applications a
            ON a.user_id = applicant.id

        ORDER BY cf.id DESC
    """, fetch="all")
