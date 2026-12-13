"""
app.py - The Flask web application (all the pages / routes).

PYTHON CONCEPTS DEMONSTRATED IN THIS FILE
  * Functions            : each page is a function; helper functions load and evaluate data
  * Selection statements : if / elif / else decide roles, redirects and which messages to show
  * Exception handling   : try/except around database and number conversions
  * Dictionaries         : session, form data and result dictionaries
"""
import os
import secrets
from services.psgc import get_barangays, PSGCServiceError
from functools import wraps
from datetime import timedelta
from app_context import evaluate_saved_application
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from flask import (Flask, render_template, request, redirect, url_for,
                   flash, session, g, abort, jsonify, send_file)

import database as db
import scoring
from models import Applicant, get_criteria, CRITERIA_TYPES
from document_storage import (
    DOCUMENT_TYPES, MAX_DOCUMENT_SIZE, DocumentUploadError,
    aggregate_document_status, validate_document_upload, store_document_file
)

app = Flask(__name__)
app.config["DOCUMENT_UPLOAD_FOLDER"] = os.path.abspath(
    os.environ.get("UPLOAD_FOLDER", "").strip()
) if os.environ.get("UPLOAD_FOLDER", "").strip() else os.path.join(
    app.instance_path, "private_uploads"
)
app.config["MAX_CONTENT_LENGTH"] = (
    MAX_DOCUMENT_SIZE * len(DOCUMENT_TYPES) + 1024 * 1024
)
# SECRET_KEY signs the login cookie. On Render, set it as an environment variable.
# Use a stable private key in .env for development or in the host environment.
PRODUCTION = (os.environ.get("APP_ENV", "").lower() == "production"
              or os.environ.get("RENDER", "").lower() == "true")
secret = os.environ.get("SECRET_KEY", "").strip()
if PRODUCTION and (len(secret) < 32 or secret == "dev-only-secret-change-me"):
    raise RuntimeError("Set a strong SECRET_KEY (at least 32 characters) in production.")
if not secret or secret == "dev-only-secret-change-me":
    secret = secrets.token_hex(32)
app.secret_key = secret
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=PRODUCTION,
    PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
    SESSION_REFRESH_EACH_REQUEST=False,
)

EDITABLE_STATUSES = ("Pending", "For Review")  # applicants may edit only in these states


@app.errorhandler(413)
def upload_too_large(_error):
    flash(
        "The uploaded request is too large. Each supporting document must be 5 MB or smaller.",
        "danger"
    )
    if request.path.startswith("/applicant/documents/"):
        return redirect(url_for("applicant_application"))
    return redirect(url_for("apply"))


@app.template_filter("peso")
def peso(value):
    """Show numbers as money, e.g. 150000 -> PHP 150,000.00"""
    try:
        return "\u20b1{:,.2f}".format(float(value))
    except (TypeError, ValueError):
        return "-"


def bootstrap():
    """Runs when the app starts: create tables and (optionally) the first admin."""
    try:
        db.init_db()
        db.initialize_committee_queue()
        email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        password = os.environ.get("ADMIN_PASSWORD", "")
        if email and password and not db.admin_exists():
            db.create_user(os.environ.get("ADMIN_NAME", "Scholarship Coordinator"),
                           email, password, "admin")
        # Hosts without a permanent disk (for example Render's free plan) start with an
        # empty SQLite file after every restart. AUTO_SEED=true refills the demo data.
        if os.environ.get("AUTO_SEED", "").strip().lower() in ("1", "true", "yes"):
            from scripts.seed import seed_if_empty
            if seed_if_empty():
                print("Auto-seed: demo data created because the database was empty.")
    except (db.DatabaseError, ValueError, RuntimeError) as error:
        print("Startup problem:", error)


bootstrap()


# ------------------------------------------------------- login helpers
@app.before_request
def load_logged_in_user():
    """Before every request, find out who is logged in and store them in g.user."""
    g.user = None
    user_id = session.get("user_id")
    if user_id is not None:
        try:
            g.user = db.get_user_by_id(user_id)
        except db.DatabaseError:
            g.user = None
        if g.user is None:
            session.clear()


def csrf_token():
    """Session-bound token used by HTML forms and cookie-authenticated JSON APIs."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_hex(32)
        session["csrf_token"] = token
    return token


@app.context_processor
def inject_csrf_token():
    return {"csrf_token": csrf_token}


@app.before_request
def validate_csrf():
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return None
    if request.path.startswith("/api/") and g.user is None:
        return jsonify({"error": "Authentication is required."}), 401
    expected = session.get("csrf_token", "")
    supplied = request.headers.get("X-CSRF-Token", "") or request.form.get("csrf_token", "")
    if not expected or not secrets.compare_digest(expected.encode("utf-8"), supplied.encode("utf-8")):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Missing or invalid CSRF token."}), 403
        return render_template("error.html", code=403,
                               message="Security token missing or expired. Reload the form and try again."), 403
    return None


@app.route("/api/csrf-token")
def api_csrf_token():
    # Also available before login; clients must retain the same session cookie.
    response = jsonify({"csrf_token": csrf_token()})
    response.headers["Cache-Control"] = "no-store"
    return response


@app.after_request
def protect_response(response):
    if g.get("user") is not None or request.path in ("/login", "/register", "/api/csrf-token"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    return response


def login_required(view):
    """A decorator: only logged-in users may open the page."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped_view


def admin_required(view):
    """A decorator: only administrators may open the page."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        if g.user["role"] != "admin":
            flash("That page is only for scholarship administrators.", "danger")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapped_view


def committee_required(view):
    """Only committee members can access committee pages."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))

        if g.user["role"] != "committee":
            flash(
                "This page is only for committee members.",
                "danger"
            )
            return redirect(url_for("dashboard"))

        return view(*args, **kwargs)

    return wrapped_view


def current_criteria():
    return get_criteria(db.get_settings())



def load_results():
    """Load current and historical application evaluations."""

    criteria = current_criteria()
    results = []

    for row in db.get_all_applications():

        result = evaluate_saved_application(
            row,
            criteria
        )

        result["created_at"] = row["created_at"]
        result["decision_note"] = row["decision_note"]

        results.append(result)

    return results, criteria


# --------------------------------------------------------- public pages
@app.route("/")
def index():
    return render_template("index.html", criteria=current_criteria())


@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user is not None:
        return redirect(url_for("dashboard"))
    form, errors = {}, {}
    if request.method == "POST":
        form = request.form.to_dict()
        name = scoring.safe_validate(errors, "full_name", scoring.validate_full_name, form.get("full_name", ""))
        email = scoring.safe_validate(errors, "email", scoring.validate_email, form.get("email", ""))
        password = form.get("password", "")
        if len(password) < 8:
            errors["password"] = "Password must be at least 8 characters long."
        elif password != form.get("confirm_password", ""):
            errors["confirm_password"] = "The two passwords do not match."
        if not errors:
            try:
                db.create_user(name, email, password, "applicant")
                flash("Account created! You can now log in.", "success")
                return redirect(url_for("login"))
            except ValueError as error:  # email already used
                errors["email"] = str(error)
        form.pop("password", None)
        form.pop("confirm_password", None)
    return render_template("register.html", form=form, errors=errors)


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        user = db.verify_login(request.form.get("email", ""), request.form.get("password", ""))
        if user is None:
            flash("Incorrect email or password. Please try again.", "danger")
        else:
            db.log_session_activity(user["id"], "Login")
            session.clear()
            session["user_id"] = user["id"]
            session.permanent = True
            flash("Welcome back, %s!" % user["full_name"], "success")
            return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    if g.user is not None:
        try:
            db.log_session_activity(g.user["id"], "Logout")
        except (ValueError, db.DatabaseError):
            # Logout must still succeed even if the database is unavailable.
            app.logger.exception("Could not record logout activity.")
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))



@app.route("/dashboard")
@login_required
def dashboard():

    role = g.user["role"]

    if role == "admin":
        return redirect(url_for("admin_dashboard"))

    elif role == "committee":
        return redirect(url_for("committee_dashboard"))

    elif role == "applicant":
        return redirect(url_for("applicant_dashboard"))

    session.clear()
    flash("Invalid account role. Please log in again.", "danger")
    return redirect(url_for("login"))



# ---------------------------------------------------- applicant pages

@app.route("/applicant")
@login_required
def applicant_dashboard():

    if g.user["role"] != "applicant":
        flash(
            "This page is only for applicants.",
            "danger"
        )
        return redirect(url_for("dashboard"))

    row = db.get_application_by_user(
        g.user["id"]
    )

    criteria = current_criteria()

    progress = db.get_applicant_progress(
        g.user["id"]
    )

    result = None

    if row is not None:

        result = evaluate_saved_application(
    row,
    criteria
)

        result["decision_note"] = (
            row["decision_note"]
        )

        result["created_at"] = row["created_at"]
        result["updated_at"] = row["updated_at"]

    can_edit = (
        progress is not None
        and progress["can_edit"]
    )

    return render_template(
        "applicant_dashboard.html",
        result=result,
        criteria=criteria,
        can_edit=can_edit,
        progress=progress
    )




@app.route("/apply", methods=["GET", "POST"])
@login_required
def apply():

    if g.user["role"] != "applicant":
        flash(
            "Only applicants can submit applications.",
            "warning"
        )
        return redirect(url_for("dashboard"))

    existing = db.get_application_by_user(g.user["id"])
    progress = db.get_applicant_progress(g.user["id"])

    # Keep the existing application-editing policy unchanged.
    if existing is not None and (progress is None or not progress["can_edit"]):
        flash(
            "Your application is currently locked and can no longer be edited.",
            "warning"
        )
        return redirect(url_for("applicant_dashboard"))

    if existing is not None:
        form = existing
    else:
        form = {"full_name": g.user["full_name"], "email": g.user["email"]}

    errors = {}
    document_errors = {}
    documents = (
        db.get_application_documents(existing["id"])
        if existing is not None else []
    )
    documents_by_type = {item["document_type"]: item for item in documents}

    if request.method == "POST":
        form = request.form.to_dict()
        form["email"] = g.user["email"]
        clean, errors = scoring.validate_application(form)
        validated_uploads = {}

        if not errors:
            for document_type in DOCUMENT_TYPES:
                uploaded_file = request.files.get(f"document_{document_type}")
                if uploaded_file and uploaded_file.filename:
                    try:
                        validated_uploads[document_type] = validate_document_upload(
                            uploaded_file
                        )
                    except DocumentUploadError as error:
                        document_errors[document_type] = str(error)
                elif document_type not in documents_by_type:
                    document_errors[document_type] = "This supporting document is required."

        if not errors and not document_errors:
            try:
                application_id = db.save_application(g.user["id"], clean)

                for document_type, upload in validated_uploads.items():
                    stored_filename = store_document_file(
                        upload, app.config["DOCUMENT_UPLOAD_FOLDER"]
                    )
                    try:
                        old_filename = db.upsert_application_document(
                            application_id=application_id,
                            document_type=document_type,
                            original_filename=upload["original_filename"],
                            stored_filename=stored_filename,
                            mime_type=upload["mime_type"],
                            file_size=upload["file_size"],
                            actor_id=g.user["id"]
                        )
                    except Exception:
                        try:
                            os.remove(os.path.join(
                                app.config["DOCUMENT_UPLOAD_FOLDER"],
                                stored_filename
                            ))
                        except OSError:
                            pass
                        raise

                    if old_filename:
                        old_path = os.path.join(
                            app.config["DOCUMENT_UPLOAD_FOLDER"], old_filename
                        )
                        try:
                            os.remove(old_path)
                        except FileNotFoundError:
                            pass

                flash(
                    "Application submitted successfully with all required supporting documents!"
                    if existing is None
                    else "Application changes and supporting documents saved successfully!",
                    "success"
                )
                return redirect(url_for("applicant_dashboard"))

            except (ValueError, db.DatabaseError, OSError) as error:
                flash(str(error), "warning")

        if errors or document_errors:
            flash("Please correct the highlighted fields and document uploads.", "danger")

    return render_template(
        "application_form.html",
        form=form,
        errors=errors,
        document_errors=document_errors,
        documents_by_type=documents_by_type,
        document_types=DOCUMENT_TYPES,
        editing=existing is not None,
        criteria=current_criteria(),
        year_levels=scoring.YEAR_LEVELS
    )


@app.route("/applicant/application")
@login_required
def applicant_application():

    if g.user["role"] != "applicant":
        return redirect(url_for("dashboard"))

    application = db.get_application_by_user(
        g.user["id"]
    )

    if application is None:
        return redirect(url_for("apply"))

    progress = db.get_applicant_progress(
        g.user["id"]
    )

    can_edit = (
        progress is not None
        and progress["can_edit"]
    )

    documents = db.get_application_documents(application["id"])
    can_replace_documents = (
        progress is not None
        and progress["workflow_status"] == "Submitted"
        and progress["review_cycle"] > 1
    )

    return render_template(
        "applicant_application.html",
        application=application,
        progress=progress,
        can_edit=can_edit,
        documents=documents,
        document_types=DOCUMENT_TYPES,
        can_replace_documents=can_replace_documents
    )


@app.route(
    "/applicant/documents/<int:application_id>",
    methods=["POST"]
)
@login_required
def replace_application_documents(application_id):
    if g.user["role"] != "applicant":
        abort(403)

    application = db.get_application(application_id)
    if application is None or application["user_id"] != g.user["id"]:
        abort(404)

    progress = db.get_applicant_progress(g.user["id"])
    if (
        progress is None
        or progress["workflow_status"] != "Submitted"
        or progress["review_cycle"] <= 1
    ):
        abort(403)

    existing_documents = {
        item["document_type"]: item
        for item in db.get_application_documents(application_id)
    }
    saved_count = 0

    for document_type in DOCUMENT_TYPES:
        current = existing_documents.get(document_type)
        if current is not None and current["status"] != "Needs Correction":
            continue

        uploaded_file = request.files.get(f"document_{document_type}")
        if uploaded_file is None or not uploaded_file.filename:
            continue

        try:
            upload = validate_document_upload(uploaded_file)
            stored_filename = store_document_file(
                upload, app.config["DOCUMENT_UPLOAD_FOLDER"]
            )
            try:
                old_filename = db.upsert_application_document(
                    application_id=application_id,
                    document_type=document_type,
                    original_filename=upload["original_filename"],
                    stored_filename=stored_filename,
                    mime_type=upload["mime_type"],
                    file_size=upload["file_size"],
                    actor_id=g.user["id"]
                )
            except Exception:
                try:
                    os.remove(os.path.join(
                        app.config["DOCUMENT_UPLOAD_FOLDER"], stored_filename
                    ))
                except OSError:
                    pass
                raise

            if old_filename:
                try:
                    os.remove(os.path.join(
                        app.config["DOCUMENT_UPLOAD_FOLDER"], old_filename
                    ))
                except FileNotFoundError:
                    pass
            saved_count += 1
        except (DocumentUploadError, db.DatabaseError, OSError, ValueError) as error:
            flash(str(error), "danger")
            return redirect(url_for("applicant_application"))

    if saved_count:
        flash(
            f"{saved_count} supporting document(s) uploaded. "
            "They are now waiting for committee verification.",
            "success"
        )
    else:
        flash("Select at least one document marked Needs Correction.", "warning")

    return redirect(url_for("applicant_application"))


@app.route("/documents/<int:document_id>/download")
@login_required
def download_application_document(document_id):
    document = db.get_application_document(document_id)
    if document is None:
        abort(404)

    application = db.get_application(document["application_id"])
    if application is None:
        abort(404)

    allowed = False
    if g.user["role"] == "admin":
        allowed = True
    elif g.user["role"] == "applicant":
        allowed = application["user_id"] == g.user["id"]
    elif g.user["role"] == "committee":
        allowed = db.committee_can_access_documents(
            application["id"], g.user["id"]
        )

    if not allowed:
        abort(404)

    upload_folder = os.path.realpath(app.config["DOCUMENT_UPLOAD_FOLDER"])
    file_path = os.path.realpath(
        os.path.join(upload_folder, document["stored_filename"])
    )
    if os.path.commonpath([upload_folder, file_path]) != upload_folder:
        abort(404)
    if not os.path.isfile(file_path):
        abort(404)

    response = send_file(
        file_path,
        mimetype="application/octet-stream",
        as_attachment=True,
        download_name=document["original_filename"],
        conditional=False,
        max_age=0
    )
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.route("/applicant/guide")
@login_required
def applicant_guide():

    if g.user["role"] != "applicant":
        return redirect(url_for("dashboard"))

    return render_template("how_it_works.html")


# ---------------------------------------------------- committee pages


@app.route("/committee/queue", endpoint="committee_queue")
@app.route("/committee/active", endpoint="committee_active")
@app.route("/committee/completed", endpoint="committee_completed")
@app.route("/committee")
@committee_required
def committee_dashboard():

    queue = db.get_committee_queue(g.user["id"])

    active_reviews = db.get_my_active_reviews(
        g.user["id"]
    )

    completed_reviews = db.get_my_completed_reviews(
        g.user["id"]
    )

    stats = {
        "available": len(queue),
        "active": len(active_reviews),
        "completed": len(completed_reviews)
    }

    return render_template(
        "committee_dashboard.html",
        queue=queue,
        active_reviews=active_reviews,
        completed_reviews=completed_reviews,
        stats=stats
    )


@app.route(
    "/committee/reviews/<int:review_id>/claim",
    methods=["POST"]
)
@committee_required
def committee_claim(review_id):

    try:
        success = db.claim_application(
            review_id,
            g.user["id"]
        )

        if success:
            flash(
                "Application claimed successfully.",
                "success"
            )
            return redirect(url_for("committee_active"))

        flash(
            "This application is no longer available.",
            "warning"
        )

    except (ValueError, db.DatabaseError) as error:
        flash(str(error), "danger")

    return redirect(url_for("committee_queue"))


@app.route("/committee/reviews/<int:review_id>",
           methods=["GET", "POST"])
@committee_required
def committee_review(review_id):

    review = db.get_assigned_review(
        review_id,
        g.user["id"]
    )

    if review is None:
        flash(
            "This review is unavailable or not assigned to you.",
            "danger"
        )
        return redirect(url_for("committee_active"))


    results, criteria = load_results()

    ranked = scoring.rank_applicants(results)

    result = scoring.evaluate_application(
        Applicant.from_dict(review),
        criteria
    )

    rank = next(
        (
            item.get("rank")
            for item in ranked
            if item["id"] == review["id"]
        ),
        None
    )

    if request.method == "POST":

        recommendation = request.form.get(
            "recommendation", ""
        )

        documents = db.get_application_documents(review["id"])
        try:
            for document in documents:
                status_value = request.form.get(
                    f"document_status_{document['id']}", document["status"]
                )
                document_remarks = request.form.get(
                    f"document_remarks_{document['id']}", ""
                )
                db.update_application_document_review(
                    document["id"], review_id, g.user["id"],
                    status_value, document_remarks
                )

            document_status = aggregate_document_status(
                db.get_application_documents(review["id"])
            )
        except (ValueError, db.DatabaseError) as error:
            flash(str(error), "danger")
            document_status = None

        remarks = request.form.get(
            "remarks", ""
        ).strip()

        try:
            if document_status is None:
                raise ValueError("Please correct the document verification fields.")

            db.submit_committee_review(
                review_id,
                g.user["id"],
                recommendation,
                document_status,
                remarks
            )

            flash(
                "Evaluation successfully submitted "
                "to the Scholarship Coordinator.",
                "success"
            )

            return redirect(url_for("committee_completed"))

        except (ValueError, db.DatabaseError) as error:
            flash(str(error), "danger")


    # Retrieve previous evaluation and return instructions.
    previous_review = None
    return_instruction = None

    if review["review_cycle"] > 1:

        review_history = db.get_application_review_history(
            review["id"]
        )

        previous_review = next(
            (
                item for item in review_history
                if item["review_cycle"]
                == review["review_cycle"] - 1
                and item["review_status"] == "Returned"
            ),
            None
        )

        decision_history = db.get_final_decision_history(
            review["id"]
        )

        return_instruction = next(
            (
                item for item in decision_history
                if item["decision"] == "Returned"
            ),
            None
        )

    return render_template(
        "committee_review.html",
        review=review,
        result=result,
        criteria=criteria,
        rank=rank,
        previous_review=previous_review,
        return_instruction=return_instruction,
        documents=db.get_application_documents(review["id"]),
        document_types=DOCUMENT_TYPES,
        computed_document_status=aggregate_document_status(
            db.get_application_documents(review["id"])
        )
    )



@app.route(
    "/committee/reviews/<int:review_id>/release",
    methods=["POST"]
)
@committee_required
def committee_release(review_id):

    try:
        success = db.release_committee_review(
            review_id,
            g.user["id"]
        )

        if success:
            flash(
                "Application returned to the shared queue.",
                "success"
            )
        else:
            flash(
                "Unable to release this review.",
                "warning"
            )

    except (ValueError, db.DatabaseError) as error:
        flash(str(error), "danger")

    return redirect(url_for("committee_queue"))
# -------------------------------------------------------- admin pages

@app.route("/admin")
@admin_required
def admin_dashboard():

    results, criteria = load_results()

    stats = scoring.build_dashboard_stats(results)

    queue = db.get_coordinator_queue()

    return render_template(
        "coordinator_dashboard.html",
        stats=stats,
        queue=queue,
        criteria=criteria
    )


@app.route("/admin/review-queue")
@admin_required
def admin_review_queue():
    queue = db.get_coordinator_queue()

    return render_template(
        "coordinator_dashboard.html",
        queue=queue
    )

@app.route("/admin/overview")
@admin_required
def admin_overview():

    results, criteria = load_results()

    stats = scoring.build_dashboard_stats(results)

    ranked = scoring.rank_applicants(results)

    return render_template(
        "admin_dashboard.html",
        stats=stats,
        ranked=ranked[:10],
        criteria=criteria
    )


@app.route(
    "/admin/reviews/<int:review_id>",
    methods=["GET", "POST"]
)
@admin_required
def coordinator_review(review_id):

    queue = db.get_coordinator_queue()

    review = next(
        (
            item for item in queue
            if item["review_id"] == review_id
        ),
        None
    )

    if review is None:
        flash(
            "This evaluation is no longer available "
            "for a final decision.",
            "warning"
        )

        return redirect(
            url_for("admin_review_queue")
        )

    if request.method == "POST":

        decision = request.form.get(
            "decision", ""
        )

        comments = request.form.get(
            "comments", ""
        ).strip()

        try:

            db.record_decision(
                application_id=review["id"],
                decision=decision,
                admin_id=g.user["id"],
                admin_name=g.user["full_name"],
                comments=comments,
                expected_review_id=review_id
            )

            if decision == "Returned":

                flash(
                    "Application returned to the shared "
                    "committee queue for re-evaluation.",
                    "success"
                )

            else:

                flash(
                    f"Application successfully {decision.lower()}.",
                    "success"
                )

            return redirect(
                url_for("admin_review_queue")
            )

        except (ValueError, db.DatabaseError) as error:
            flash(str(error), "danger")

    results, criteria = load_results()

    ranked = scoring.rank_applicants(results)

    result = scoring.evaluate_application(
        Applicant.from_dict(review),
        criteria
    )

    rank = next(
        (
            item.get("rank")
            for item in ranked
            if item["id"] == review["id"]
        ),
        None
    )

    review_history = db.get_application_review_history(
        review["id"]
    )

    decision_history = db.get_final_decision_history(
        review["id"]
    )

    return render_template(
        "coordinator_review.html",
        review=review,
        result=result,
        criteria=criteria,
        rank=rank,
        review_history=review_history,
        decision_history=decision_history,
        documents=db.get_application_documents(review["id"]),
        document_types=DOCUMENT_TYPES
    )


@app.route("/admin/applications")
@admin_required
def admin_applications():
    results, criteria = load_results()
    return render_template("admin_applications.html", results=results, criteria=criteria)


@app.route("/admin/applications/<int:application_id>")
@admin_required
def admin_application_detail(application_id):
    results, criteria = load_results()
    ranked = scoring.rank_applicants(results)  # sets the "rank" key on qualified ones
    result = None
    for item in results:
        if item["id"] == application_id:
            result = item
    if result is None:
        abort(404)
    logs = db.get_audit_logs(application_id)
    return render_template("application_detail.html", r=result, criteria=criteria,
                           logs=logs, total_ranked=len(ranked), decisions=scoring.DECISIONS)



@app.route(
    "/admin/applications/<int:application_id>/decision",
    methods=["POST"]
)
@admin_required
def record_decision(application_id):

    flash(
        "Please use the Coordinator Review Queue "
        "to make an official decision.",
        "warning"
    )

    return redirect(
        url_for("admin_review_queue")
    )




@app.route("/admin/rankings")
@admin_required
def rankings():

    results, criteria = load_results()

    ranked = scoring.rank_applicants(results)

    not_qualified = [
        item for item in results
        if not item["eligible"]
        and item.get("ranking_comparable", True)
    ]

    historical = [
        item for item in results
        if not item.get("ranking_comparable", True)
    ]

    return render_template(
        "rankings.html",
        ranked=ranked,
        not_qualified=not_qualified,
        historical=historical,
        criteria=criteria
    )





@app.route("/admin/settings", methods=["GET", "POST"])
@admin_required
def admin_settings():

    errors = {}
    form = db.get_settings()

    if request.method == "POST":

        form = request.form.to_dict()

        clean, errors = scoring.validate_settings(form)

        if not errors:

            db.save_settings(
                clean,
                actor_id=g.user["id"]
            )

            flash(
                "Scholarship criteria saved. Active applications "
                "will use the updated requirements. Saved final "
                "evaluations remain unchanged.",
                "success"
            )

            return redirect(url_for("admin_settings"))

        flash(
            "Please fix the highlighted fields.",
            "danger"
        )

    return render_template(
        "admin_settings.html",
        form=form,
        errors=errors,
        types=CRITERIA_TYPES
    )


@app.route("/admin/conflicts", methods=["GET", "POST"])
@admin_required
def admin_conflicts():

    if request.method == "POST":

        committee_member_id = request.form.get(
            "committee_member_id",
            type=int
        )

        applicant_user_id = request.form.get(
            "applicant_user_id",
            type=int
        )

        reason = request.form.get(
            "reason", ""
        ).strip()

        if not committee_member_id or not applicant_user_id:

            flash(
                "Please select a committee member and applicant.",
                "warning"
            )

            return redirect(url_for("admin_conflicts"))

        try:

            conflict_id = db.register_committee_conflict(
                committee_member_id,
                applicant_user_id,
                reason,
                actor_id=g.user["id"]
            )

            if conflict_id:

                flash(
                    "Conflict of interest successfully registered.",
                    "success"
                )

            else:

                flash(
                    "A conflict between these accounts "
                    "is already registered.",
                    "warning"
                )

        except (ValueError, db.DatabaseError) as error:

            flash(str(error), "danger")

        return redirect(url_for("admin_conflicts"))

    return render_template(
        "admin_conflicts.html",
        committee_members=db.get_conflict_committee_members(),
        applicants=db.get_conflict_applicants(),
        conflicts=db.get_registered_conflicts()
    )


@app.route("/admin/audit")
@admin_required
def audit_trail():
    role = request.args.get("role", "")
    if role not in ("applicant", "committee", "admin"):
        role = ""
    return render_template(
        "audit_trail.html",
        logs=db.get_audit_logs(),
        activities=db.get_activity_logs(role=role or None, limit=200),
        stats=db.get_activity_stats(),
        selected_role=role
    )


# ------------------------------------------------------ ELEC4 case-study pages
@app.route("/architecture")
def architecture():
    return render_template("architecture.html")

@app.route("/compare")
def compare():
    return render_template("compare.html")

@app.route("/how-it-works")
def how_it_works():
    return render_template("how_it_works.html")

@app.route("/pipeline", methods=["GET", "POST"])
@admin_required
def pipeline_page():
    if request.method == "POST":
        from pipeline.run import run_pipeline
        result = run_pipeline()
        flash("Pipeline finished." if result["status"] == "done" else "Pipeline failed.",
              "success" if result["status"] == "done" else "danger")
        return redirect(url_for("pipeline_page"))
    latest = db.get_latest_pipeline_run()
    result = dict(latest) if latest else {"status": "not run", "stages": [], "records_in": 0,
                                         "records_out": 0, "duration_ms": 0}
    result["qualified"] = sum(1 for row in db.get_processed_results() if row["eligible"])
    result["validation_errors"] = []
    return render_template("pipeline.html", result=result, latest=latest)

# ------------------------------------------------------ RESTful JSON API
def api_error(message, status):
    return jsonify({"error": message}), status


def serialize_application(row):
    """Protect internal evaluation information."""

    if row is None:
        return None

    data = dict(row)

    if g.user["role"] != "admin":

        if data["workflow_status"] not in (
            "Approved", "Rejected"
        ):
            data.pop("decision_note", None)

    return data


def api_login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            return api_error("Authentication is required.", 401)
        return view(*args, **kwargs)
    return wrapped_view

def api_admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            return api_error("Authentication is required.", 401)
        if g.user["role"] != "admin":
            return api_error("Administrator access is required.", 403)
        return view(*args, **kwargs)
    return wrapped_view

@app.route("/api/applications", methods=["GET", "POST"])
@api_login_required
def api_applications():
    if request.method == "GET":
        if g.user["role"] == "admin":
            rows = db.get_all_applications()
        else:
            row = db.get_application_by_user(g.user["id"])
            rows = [row] if row else []
        return jsonify({
            "data": [
                serialize_application(row)
                for row in rows
            ],
            "count": len(rows)
        }), 200
    if g.user["role"] != "applicant":
        return api_error("Only applicant accounts can submit an application.", 403)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return api_error("A JSON object is required.", 400)
    payload = dict(payload, email=g.user["email"])
    clean, errors = scoring.validate_application(payload)
    if errors:
        return jsonify({"error": "Please correct the application fields.", "fields": errors}), 400

    existing = db.get_application_by_user(
        g.user["id"]
    )

    progress = db.get_applicant_progress(
        g.user["id"]
    )

    if existing and (
        progress is None
        or not progress["can_edit"]
    ):
        return api_error(
            "This application can no longer be edited.",
            409
        )

    clean["email"] = g.user["email"]

    try:
        application_id = db.save_application(
            g.user["id"],
            clean
        )
    except ValueError as error:
        return api_error(str(error), 409)

    status_code = 200 if existing else 201

    return jsonify({
        "message": "Application saved.",
        "id": application_id,
        "data": serialize_application(
            db.get_application(application_id)
        )
    }), status_code

@app.route("/api/applications/<int:application_id>", methods=["GET", "PUT", "DELETE"])
@api_login_required
def api_application_detail(application_id):
    row = db.get_application(application_id)
    if row is None:
        return api_error("Application not found.", 404)
    if g.user["role"] != "admin" and row["user_id"] != g.user["id"]:
        return api_error("You do not have permission to access this application.", 403)
    if request.method == "GET":
        return jsonify({
            "data": serialize_application(row)
        }), 200
    if g.user["role"] != "admin":
        return api_error("Administrator access is required for this action.", 403)
    if request.method == "DELETE":
        return api_error(
            "Permanent deletion is disabled to preserve "
            "application records and audit history.",
            409
        )
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return api_error("A JSON object is required.", 400)
    clean, errors = scoring.validate_application(payload)
    if errors:
        return jsonify({"error": "Please correct the application fields.", "fields": errors}), 400
    clean["email"] = row["email"]
    try:
        db.save_application(row["user_id"], clean, actor_id=g.user["id"])
    except ValueError as error:
        return api_error(str(error), 409)
    return jsonify({"message": "Application updated.", "data": db.get_application(application_id)}), 200

@app.route("/api/psgc/regions", methods=["GET"])
def api_psgc_regions():
    from services.psgc import get_regions, PSGCServiceError
    try:
        return jsonify({"data": get_regions(), "source": "PSGC API"}), 200
    except PSGCServiceError as error:
        return api_error(str(error), 503)

@app.route("/api/psgc/provinces", methods=["GET"])
def api_psgc_provinces():
    from services.psgc import get_provinces, PSGCServiceError
    try:
        return jsonify({"data": get_provinces(), "source": "PSGC API"}), 200
    except PSGCServiceError as error:
        return api_error(str(error), 503)


@app.route("/api/psgc/provinces/<province_code>/cities", methods=["GET"])
def api_psgc_province_cities(province_code):
    from services.psgc import get_places_for_province, PSGCServiceError
    if not (province_code.isdigit() and len(province_code) == 10):
        return api_error("Province code must be 10 digits.", 400)
    try:
        places = get_places_for_province(province_code)
    except PSGCServiceError as error:
        return api_error(str(error), 503)
    if places is None:
        return api_error("Province not found.", 404)
    return jsonify({"data": places, "source": "PSGC API"}), 200

@app.route("/api/psgc/cities/<city_code>/barangays")
def psgc_barangays(city_code):

    if not city_code.isdigit() or len(city_code) != 10:
        return jsonify({
            "error": "Invalid city or municipality code."
        }), 400

    try:
        rows = get_barangays(city_code)

        if rows is None:
            return jsonify({
                "error": "City or municipality not found."
            }), 404

        return jsonify({
            "data": rows
        })

    except PSGCServiceError:
        return jsonify({
            "error": "The barangay directory is temporarily unavailable."
        }), 503

@app.route("/api/pipeline/run", methods=["POST"])
@api_admin_required
def api_run_pipeline():
    from pipeline.run import run_pipeline
    result = run_pipeline()
    return jsonify(result), 200 if result["status"] == "done" else 500

# ------------------------------------------------------ error pages
@app.errorhandler(db.DatabaseError)
def handle_database_error(error):
    return render_template("error.html", code=500, message=str(error)), 500


@app.errorhandler(404)
def handle_not_found(error):
    return render_template("error.html", code=404, message="Sorry, that page could not be found."), 404


if __name__ == "__main__":
    # Local development only
    app.run(
        host="127.0.0.1",
        port=8000,
        debug=(not PRODUCTION and os.environ.get("APP_DEBUG", "").lower() in ("1", "true")),
        use_reloader=False
    )
