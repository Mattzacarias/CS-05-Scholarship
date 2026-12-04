"""Required Python unittest coverage for routes, pipeline and external API service."""
import os
import tempfile
import unittest
from unittest.mock import patch, Mock

_fd, _db_path = tempfile.mkstemp(suffix=".db")
os.close(_fd)
os.environ["DATABASE_PATH"] = _db_path
os.environ["SECRET_KEY"] = "test-secret-key-only"

import database as db
from app import app
from models import Applicant
from pipeline.run import run_pipeline
from pipeline.stages import ValidateStage, CleanStage, flatten_errors
from services.psgc import get_regions, PSGCServiceError

VALID_APPLICATION = {
    "full_name": "Alex Santos", "email": "alex@example.test", "contact_number": "09171234567",
    "address": "Angeles City, Pampanga", "course": "BS Information Technology",
    "year_level": "2nd Year", "gwa": "1.50", "annual_income": "90000"
}

class ScholarshipSystemTests(unittest.TestCase):
    def setUp(self):
        db.init_db()
        conn = db.get_connection()
        conn.execute("DELETE FROM audit_logs")
        conn.execute("DELETE FROM applications")
        conn.execute("DELETE FROM users")
        conn.execute("DELETE FROM pipeline_results")
        conn.execute("DELETE FROM pipeline_runs")
        conn.commit()
        conn.close()
        app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
        self.client = app.test_client()

    def tearDown(self):
        self.client.post("/logout")

    def make_user(self, role="applicant"):
        email = "alex@example.test" if role == "applicant" else "admin@example.test"
        db.create_user("Alex Santos" if role == "applicant" else "Coordinator", email, "Password123!", role)
        self.client.post("/login", data={"email": email, "password": "Password123!"})
        return db.get_user_by_email(email)

    def test_applicant_access_modifiers_keep_values_available_through_properties(self):
        applicant = Applicant("Alex Santos", "alex@example.test", "09171234567",
                              "Angeles City, Pampanga", "BS IT", "2nd Year", 1.5, 90000)
        self.assertEqual(applicant.address, "Angeles City, Pampanga")
        self.assertEqual(applicant.annual_income, 90000.0)
        self.assertTrue(hasattr(applicant, "_address"))
        self.assertFalse(hasattr(applicant, "__annual_income"))

    def test_public_architecture_and_compare_pages(self):
        self.assertEqual(self.client.get("/architecture").status_code, 200)
        self.assertEqual(self.client.get("/compare").status_code, 200)

    def test_api_requires_login(self):
        self.assertEqual(self.client.get("/api/applications").status_code, 401)

    def test_api_create_list_and_read_application(self):
        user = self.make_user()
        response = self.client.post("/api/applications", json=VALID_APPLICATION)
        self.assertEqual(response.status_code, 201)
        application_id = response.get_json()["id"]
        self.assertEqual(self.client.get("/api/applications").get_json()["count"], 1)
        detail = self.client.get(f"/api/applications/{application_id}")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.get_json()["data"]["user_id"], user["id"])

    def test_api_rejects_invalid_application(self):
        self.make_user()
        bad = dict(VALID_APPLICATION, gwa="9")
        response = self.client.post("/api/applications", json=bad)
        self.assertEqual(response.status_code, 400)
        self.assertIn("fields", response.get_json())

    def test_api_admin_can_update_and_delete(self):
        applicant_id = db.create_user("Applicant", "applicant@example.test", "Password123!", "applicant")
        db.save_application(applicant_id, {**VALID_APPLICATION, "email":"applicant@example.test"})
        application_id = db.get_application_by_user(applicant_id)["id"]
        self.make_user("admin")
        changed = dict(VALID_APPLICATION, full_name="Alex Updated", email="ignored@example.test")
        response = self.client.put(f"/api/applications/{application_id}", json=changed)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"]["full_name"], "Alex Updated")
        deleted = self.client.delete(f"/api/applications/{application_id}")
        self.assertEqual(deleted.status_code, 204)
        self.assertIsNone(db.get_application(application_id))

    def test_pipeline_positive_and_duplicate_cleaning(self):
        rows = [dict(VALID_APPLICATION, id=1), dict(VALID_APPLICATION, id=2, full_name=" Alex   Santos ")]
        result = run_pipeline(rows)
        self.assertEqual(result["status"], "done")
        self.assertEqual(result["records_in"], 2)
        self.assertEqual(result["records_out"], 1)
        self.assertEqual(result["duplicates_removed"], 1)
        self.assertEqual(len(result["stages"]), 6)
        self.assertIsNotNone(db.get_latest_pipeline_run())
        self.assertEqual(len(db.get_processed_results()), 1)

    def test_pipeline_rejects_invalid_boundary_value(self):
        stage = ValidateStage()
        context = {}
        self.assertEqual(stage.run([dict(VALID_APPLICATION, gwa="5.1")], context), [])
        self.assertEqual(len(context["errors"]), 1)
        self.assertEqual(stage.run([dict(VALID_APPLICATION, gwa="1.0")], {}).__len__(), 1)

    def test_clean_stage_trims_and_normalizes(self):
        row = dict(VALID_APPLICATION, full_name="  Alex   Santos ", email=" ALEX@EXAMPLE.TEST ")
        cleaned = CleanStage().run([row], {})
        self.assertEqual(cleaned[0]["full_name"], "Alex Santos")
        self.assertEqual(cleaned[0]["email"], "alex@example.test")

    def test_admin_can_run_pipeline_api(self):
        self.make_user("admin")
        response = self.client.post("/api/pipeline/run")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "done")

    def test_applicant_cannot_run_admin_pipeline_api(self):
        self.make_user("applicant")
        response = self.client.post("/api/pipeline/run")
        self.assertEqual(response.status_code, 403)
        self.assertIn("error", response.get_json())

    def test_recursive_error_flattening(self):
        self.assertEqual(flatten_errors([[{"error":"A"}], [{"error":"B"}]]),
                         [{"error":"A"}, {"error":"B"}])

    @patch("services.psgc.urlopen")
    def test_psgc_api_success_is_normalized(self, mocked_open):
        import services.psgc as psgc
        psgc._REGIONS_CACHE = None
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = b'[{"code":"01","name":"Region I"}]'
        mocked_open.return_value = response
        self.assertEqual(get_regions(), [{"code":"01", "name":"Region I"}])
        mocked_open.assert_called_once()

    @patch("services.psgc.urlopen")
    def test_psgc_api_failure_raises_friendly_custom_error(self, mocked_open):
        import services.psgc as psgc
        psgc._REGIONS_CACHE = None
        from urllib.error import URLError
        mocked_open.side_effect = URLError("timeout")
        with self.assertRaises(PSGCServiceError):
            get_regions()

    @patch("services.psgc.urlopen")
    def test_psgc_route_returns_503_when_provider_fails(self, mocked_open):
        import services.psgc as psgc
        from urllib.error import URLError
        psgc._REGIONS_CACHE = None
        mocked_open.side_effect = URLError("offline")
        response = self.client.get("/api/psgc/regions")
        self.assertEqual(response.status_code, 503)
        self.assertIn("error", response.get_json())

if __name__ == "__main__":
    unittest.main(verbosity=2)
