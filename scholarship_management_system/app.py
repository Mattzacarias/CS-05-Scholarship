"""
app.py - The Flask web application (all the pages / routes).

PYTHON CONCEPTS DEMONSTRATED IN THIS FILE
  * Functions            : each page is a function; helper functions load and evaluate data
  * Selection statements : if / elif / else decide roles, redirects and which messages to show
  * Exception handling   : try/except around database and number conversions
  * Dictionaries         : session, form data and result dictionaries
"""
import os
from functools import wraps
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from flask import (Flask, render_template, request, redirect, url_for,
                   flash, session, g, abort, jsonify)

import database as db
import scoring
from models import Applicant, get_criteria, CRITERIA_TYPES

app = Flask(__name__)
# SECRET_KEY signs the login cookie. On Render, set it as an environment variable.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-secret-change-me")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

EDITABLE_STATUSES = ("Pending", "For Review")  # applicants may edit only in these states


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
        email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        password = os.environ.get("ADMIN_PASSWORD", "")
        if email and password and not db.admin_exists():
            db.create_user(os.environ.get("ADMIN_NAME", "Scholarship Coordinator"),
                           email, password, "admin")
    except (db.DatabaseError, ValueError) as error:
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


def current_criteria():
    return get_criteria(db.get_settings())


def load_results():
    """Evaluate every application with the current criteria. Returns (results, criteria)."""
    criteria = current_criteria()
    results = []
    for row in db.get_all_applications():
        result = scoring.evaluate_application(Applicant.from_dict(row), criteria)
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
            session.clear()
            session["user_id"] = user["id"]
            flash("Welcome back, %s!" % user["full_name"], "success")
            return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    if g.user["role"] == "admin":
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("applicant_dashboard"))


# ---------------------------------------------------- applicant pages
@app.route("/applicant")
@login_required
def applicant_dashboard():
    if g.user["role"] == "admin":
        return redirect(url_for("admin_dashboard"))
    row = db.get_application_by_user(g.user["id"])
    criteria = current_criteria()
    result = None
    if row is not None:
        result = scoring.evaluate_application(Applicant.from_dict(row), criteria)
        result["decision_note"] = row["decision_note"]
        result["created_at"] = row["created_at"]
        result["updated_at"] = row["updated_at"]
    can_edit = row is not None and row["status"] in EDITABLE_STATUSES
    return render_template("applicant_dashboard.html", result=result,
                           criteria=criteria, can_edit=can_edit)


@app.route("/apply", methods=["GET", "POST"])
@login_required
def apply():
    if g.user["role"] == "admin":
        flash("Administrators cannot submit scholarship applications.", "warning")
        return redirect(url_for("admin_dashboard"))

    existing = db.get_application_by_user(g.user["id"])
    if existing is not None and existing["status"] not in EDITABLE_STATUSES:
        flash("Your application is already %s, so it can no longer be edited." % existing["status"], "warning")
        return redirect(url_for("applicant_dashboard"))

    if existing is not None:
        form = existing
    else:
        form = {"full_name": g.user["full_name"], "email": g.user["email"]}
    errors = {}

    if request.method == "POST":
        form = request.form.to_dict()
        clean, errors = scoring.validate_application(form)
        if not errors:
            db.save_application(g.user["id"], clean)
            if existing is None:
                flash("Application submitted successfully!", "success")
            else:
                flash("Application updated successfully!", "success")
            return redirect(url_for("applicant_dashboard"))
        flash("Please fix the highlighted fields and submit again.", "danger")

    return render_template("application_form.html", form=form, errors=errors,
                           editing=existing is not None, criteria=current_criteria(),
                           year_levels=scoring.YEAR_LEVELS)


# -------------------------------------------------------- admin pages
@app.route("/admin")
@admin_required
def admin_dashboard():
    results, criteria = load_results()
    stats = scoring.build_dashboard_stats(results)
    ranked = scoring.rank_applicants(results)
    return render_template("admin_dashboard.html", stats=stats, ranked=ranked[:10], criteria=criteria)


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


@app.route("/admin/applications/<int:application_id>/decision", methods=["POST"])
@admin_required
def record_decision(application_id):
    decision = request.form.get("decision", "")
    comments = request.form.get("comments", "").strip()
    application = db.get_application(application_id)
    if application is None:
        abort(404)

    # SELECTION STATEMENTS: validate the committee's decision before saving it.
    if decision not in scoring.DECISIONS:
        flash("Please choose a valid decision.", "danger")
    elif comments == "":
        flash("Please write a reason or comment for this decision.", "danger")
    else:
        eligible, reasons = current_criteria().check_eligibility(Applicant.from_dict(application))
        if decision == "Approved" and not eligible:
            flash("This applicant does not meet the requirements, so the application cannot be approved. "
                  "You may reject it or change the criteria first.", "danger")
        else:
            db.record_decision(application_id, decision, g.user["id"], g.user["full_name"], comments)
            flash("Decision saved: %s is now marked as %s." % (application["full_name"], decision), "success")
    return redirect(url_for("admin_application_detail", application_id=application_id))


@app.route("/admin/rankings")
@admin_required
def rankings():
    results, criteria = load_results()
    ranked = scoring.rank_applicants(results)
    not_qualified = [item for item in results if not item["eligible"]]
    return render_template("rankings.html", ranked=ranked, not_qualified=not_qualified, criteria=criteria)


@app.route("/admin/settings", methods=["GET", "POST"])
@admin_required
def admin_settings():
    errors = {}
    form = db.get_settings()
    if request.method == "POST":
        form = request.form.to_dict()
        clean, errors = scoring.validate_settings(form)
        if not errors:
            db.save_settings(clean)
            flash("Scholarship criteria saved. All applicants were re-evaluated automatically.", "success")
            return redirect(url_for("admin_settings"))
        flash("Please fix the highlighted fields.", "danger")
    return render_template("admin_settings.html", form=form, errors=errors, types=CRITERIA_TYPES)


@app.route("/admin/audit")
@admin_required
def audit_trail():
    return render_template("audit_trail.html", logs=db.get_audit_logs())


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

@app.route("/pipeline")
@admin_required
def pipeline_page():
    from pipeline.run import run_pipeline
    result = run_pipeline()
    latest = db.get_latest_pipeline_run()
    return render_template("pipeline.html", result=result, latest=latest)

# ------------------------------------------------------ RESTful JSON API
def api_error(message, status):
    return jsonify({"error": message}), status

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
        return jsonify({"data": rows, "count": len(rows)}), 200
    if g.user["role"] != "applicant":
        return api_error("Only applicant accounts can submit an application.", 403)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return api_error("A JSON object is required.", 400)
    clean, errors = scoring.validate_application(payload)
    if errors:
        return jsonify({"error": "Please correct the application fields.", "fields": errors}), 400
    existing = db.get_application_by_user(g.user["id"])
    if existing and existing["status"] not in EDITABLE_STATUSES:
        return api_error("This application can no longer be edited.", 409)
    clean["email"] = g.user["email"]
    application_id = db.save_application(g.user["id"], clean)
    status_code = 200 if existing else 201
    return jsonify({"message": "Application saved.", "id": application_id, "data": db.get_application(application_id)}), status_code

@app.route("/api/applications/<int:application_id>", methods=["GET", "PUT", "DELETE"])
@api_login_required
def api_application_detail(application_id):
    row = db.get_application(application_id)
    if row is None:
        return api_error("Application not found.", 404)
    if g.user["role"] != "admin" and row["user_id"] != g.user["id"]:
        return api_error("You do not have permission to access this application.", 403)
    if request.method == "GET":
        return jsonify({"data": row}), 200
    if g.user["role"] != "admin":
        return api_error("Administrator access is required for this action.", 403)
    if request.method == "DELETE":
        db.delete_application(application_id)
        return "", 204
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return api_error("A JSON object is required.", 400)
    clean, errors = scoring.validate_application(payload)
    if errors:
        return jsonify({"error": "Please correct the application fields.", "fields": errors}), 400
    clean["email"] = row["email"]
    db.save_application(row["user_id"], clean)
    return jsonify({"message": "Application updated.", "data": db.get_application(application_id)}), 200

@app.route("/api/psgc/regions", methods=["GET"])
def api_psgc_regions():
    from services.psgc import get_regions, PSGCServiceError
    try:
        return jsonify({"data": get_regions(), "source": "PSGC API"}), 200
    except PSGCServiceError as error:
        return api_error(str(error), 503)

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
    # Local development only. On Render the app is started with: gunicorn app:app
   app.run(debug=True, port=5001)
