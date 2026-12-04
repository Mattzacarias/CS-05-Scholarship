"""Verify new logging against an isolated, disposable SQLite database."""
import os
import tempfile
from contextlib import closing
from unittest.mock import patch
from tests.csrf_helpers import csrf_request


def main():
    old_path = os.environ.get("DATABASE_PATH")
    with tempfile.TemporaryDirectory() as folder:
        os.environ["DATABASE_PATH"] = os.path.join(folder, "audit_test.db")
        try:
            import database as db
            with patch.dict(os.environ, {"ADMIN_EMAIL": "", "ADMIN_PASSWORD": "", "APP_ENV": "development", "RENDER": "false"}):
                from app import app

            db.init_db()
            password = "LocalTestOnly123!"
            applicant = db.create_user("Demo Applicant", "audit-applicant@example.test", password, "applicant")
            member = db.create_user("Demo Reviewer", "audit-reviewer@example.test", password, "committee")
            admin = db.create_user("Demo Coordinator", "audit-admin@example.test", password, "admin")
            second = db.create_user("Second Applicant", "audit-second@example.test", password, "applicant")

            data = {
                "full_name": "Demo Applicant", "email": "audit-applicant@example.test",
                "contact_number": "09170000000", "address": "Demo Town, Pangasinan",
                "course": "BS Information Technology", "year_level": "4th Year",
                "gwa": 1.5, "annual_income": 50000
            }
            app_id = db.save_application(applicant, data)
            db.save_application(applicant, data)
            other_data = dict(data, full_name="Second Applicant", email="audit-second@example.test")
            other_id = db.save_application(second, other_data)

            # Login, coordinator API update, settings update and logout.
            app.config.update(TESTING=True, SESSION_COOKIE_SECURE=False)
            with app.test_client() as client:
                response = csrf_request(client, "POST", "/login", data={"email": "audit-admin@example.test", "password": password})
                assert response.status_code == 302
                response = csrf_request(client, "PUT", f"/api/applications/{other_id}", json=other_data)
                assert response.status_code == 200, response.get_data(as_text=True)
                settings = dict(db.DEFAULT_SETTINGS)
                response = csrf_request(client, "POST", "/admin/settings", data=settings)
                assert response.status_code == 302
                response = csrf_request(client, "POST", "/logout")
                assert response.status_code == 302
            print("PASS: Applicant updates, coordinator API attribution, settings, login and logout")

            db.initialize_committee_queue()
            review_id = next(r["review_id"] for r in db.get_committee_queue() if r["application_id"] == app_id)
            assert db.claim_application(review_id, member)
            assert not db.claim_application(review_id, member)
            assert db.release_committee_review(review_id, member)
            assert db.claim_application(review_id, member)
            db.submit_committee_review(review_id, member, "Recommend Approval", "Complete", "Synthetic test evaluation.")
            db.record_decision(app_id, "Returned", admin, "Demo Coordinator", "Synthetic return.", expected_review_id=review_id)
            new_review = next(r["review_id"] for r in db.get_committee_queue() if r["application_id"] == app_id)
            assert db.claim_application(new_review, member)
            db.submit_committee_review(new_review, member, "Recommend Approval", "Complete", "Synthetic re-evaluation.")
            db.record_decision(app_id, "Approved", admin, "Demo Coordinator", "Synthetic approval.", expected_review_id=new_review)
            other_review = next(r["review_id"] for r in db.get_committee_queue() if r["application_id"] == other_id)
            assert db.claim_application(other_review, member)
            db.submit_committee_review(other_review, member, "Recommend Rejection", "Incomplete", "Synthetic rejection.")
            db.record_decision(other_id, "Rejected", admin, "Demo Coordinator", "Synthetic rejection.", expected_review_id=other_review)
            print("PASS: Claim, release, evaluation, return, approval and rejection")

            logs = db.get_activity_logs(limit=1000)
            expected = {
                "Application Submitted", "Application Updated", "Application Claimed",
                "Application Released", "Evaluation Submitted", "Application Approved",
                "Application Rejected", "Application Returned", "Scholarship Settings Updated",
                "Login", "Logout"
            }
            assert expected <= {r["action"] for r in logs}
            admin_update = next(r for r in logs if r["action"] == "Application Updated" and r["application_id"] == other_id)
            assert admin_update["actor_id"] == admin and admin_update["actor_role"] == "admin"
            assert sum(r["action"] == "Application Claimed" for r in logs) == 4
            assert db.get_activity_stats()["total"] == len(logs)
            assert all(r["actor_role"] == "committee" for r in db.get_activity_logs(role="committee"))
            assert db.get_final_decision_history(app_id)[0]["decision"] == "Approved"
            assert db.get_audit_logs(app_id)[0]["decision"] == "Approved"
            print("PASS: Audit records, role filters, and existing decision history")

            # Simulate audit insert failure on a new application: operation must roll back.
            third = db.create_user("Third Applicant", "audit-third@example.test", password, "applicant")
            count = db.get_activity_stats()["total"]
            with patch.object(db, "record_activity", side_effect=RuntimeError("Simulated log failure")):
                try:
                    db.save_application(third, dict(data, email="audit-third@example.test"))
                except RuntimeError:
                    pass
                else:
                    raise AssertionError("Application should not survive a logging failure.")
            assert db.get_application_by_user(third) is None
            assert db.get_activity_stats()["total"] == count
            with closing(db.get_connection()) as conn:
                assert not conn.execute("PRAGMA foreign_key_check").fetchall()
            print("PASS: Transaction rollback and database integrity")

            # Check access and data passed to the audit template without needing other templates.
            with app.test_client() as client:
                with client.session_transaction() as session:
                    session["user_id"] = applicant
                assert client.get("/admin/audit").status_code == 302
                with client.session_transaction() as session:
                    session["user_id"] = admin
                with patch("app.render_template", return_value="audit test") as render:
                    assert client.get("/admin/audit?role=committee").status_code == 200
                    assert render.call_args.kwargs["selected_role"] == "committee"
                    assert all(r["actor_role"] == "committee" for r in render.call_args.kwargs["activities"])
            print("PASS: Coordinator audit route and role access restriction")
            print("ALL ACTIVITY LOGGING CHECKS PASSED")
        finally:
            if old_path is None:
                os.environ.pop("DATABASE_PATH", None)
            else:
                os.environ["DATABASE_PATH"] = old_path


if __name__ == "__main__":
    main()
