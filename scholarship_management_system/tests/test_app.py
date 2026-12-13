"""Website tests: register, login, apply, admin decision and audit trail."""
import io
from tests.csrf_helpers import csrf_request
import database as db

APPLICATION = {
    "full_name": "Ana Cruz",
    "email": "ana@example.com",
    "contact_number": "09171234567",
    "address": "Lingayen, Pangasinan",
    "course": "BS IT",
    "year_level": "2nd Year",
    "gwa": "1.50",
    "annual_income": "90000"
}


def application_with_documents(**overrides):
    data = dict(APPLICATION, **overrides)
    for field, filename in [
        ("document_certificate_registration", "cor.pdf"),
        ("document_certificate_grades", "grades.pdf"),
        ("document_certificate_indigency", "indigency.pdf"),
        ("document_proof_family_income", "income.pdf"),
        ("document_certificate_residency", "residency.pdf"),
    ]:
        data[field] = (io.BytesIO(b"%PDF-1.7\nvalid test document"), filename)
    return data


def register_and_login(client, email="ana@example.com", password="password123"):
    csrf_request(client, "POST", "/register", data={"full_name": "Ana Cruz", "email": email,
                                   "password": password, "confirm_password": password})
    return csrf_request(client, "POST", "/login", data={"email": email, "password": password}, follow_redirects=True)


def make_admin_client(client):
    db.create_user("Coordinator", "admin@example.com", "adminpass1", "admin")
    return csrf_request(client, "POST", "/login", data={"email": "admin@example.com", "password": "adminpass1"},
                       follow_redirects=True)


def test_home_page_loads(client):
    assert client.get("/").status_code == 200


def test_password_is_hashed(client):
    register_and_login(client)
    user = db.get_user_by_email("ana@example.com")
    assert user["password_hash"] != "password123"
    assert user["password_hash"].startswith(("scrypt:", "pbkdf2:"))


def test_register_rejects_duplicate_email_and_short_password(client):
    register_and_login(client)
    csrf_request(client, "POST", "/logout")  # logged-in users are redirected away from /register
    response = csrf_request(client, "POST", "/register", data={"full_name": "Other", "email": "ana@example.com",
                                              "password": "password123", "confirm_password": "password123"})
    assert b"already registered" in response.data
    response = csrf_request(client, "POST", "/register", data={"full_name": "Other", "email": "o@example.com",
                                              "password": "short", "confirm_password": "short"})
    assert b"at least 8 characters" in response.data


def test_wrong_password_is_rejected(client):
    register_and_login(client)
    csrf_request(client, "POST", "/logout")
    response = csrf_request(client, "POST", "/login", data={"email": "ana@example.com", "password": "wrong"}, follow_redirects=True)
    assert b"Incorrect email or password" in response.data


def test_pages_need_login(client):
    assert client.get("/apply").status_code == 302
    assert client.get("/admin").status_code == 302


def test_applicant_cannot_open_admin_pages(client):
    register_and_login(client)
    response = client.get("/admin", follow_redirects=True)
    assert b"only for scholarship administrators" in response.data


def test_submit_application_and_see_eligibility(client):
    register_and_login(client)
    response = csrf_request(client, "POST", "/apply", data=application_with_documents(), follow_redirects=True)
    assert b"Application submitted successfully" in response.data
    assert b"Qualified" in response.data


def test_invalid_application_shows_errors(client):
    register_and_login(client)
    bad = dict(APPLICATION, gwa="7", annual_income="-5")
    response = csrf_request(client, "POST", "/apply", data=bad)
    assert b"GWA cannot be higher than 5.0" in response.data
    assert b"cannot be negative" in response.data
    assert db.get_all_applications() == []


def test_not_qualified_reason_is_displayed(client):
    register_and_login(client)
    response = csrf_request(client, "POST", "/apply", data=application_with_documents(gwa="3.0"), follow_redirects=True)
    assert b"Not Qualified" in response.data
    assert b"above the maximum allowed GWA" in response.data


def test_full_admin_workflow(client):
    register_and_login(client)
    csrf_request(client, "POST", "/apply", data=application_with_documents())
    csrf_request(client, "POST", "/logout")
    make_admin_client(client)

    for url in ["/admin", "/admin/applications", "/admin/applications/1", "/admin/rankings",
                "/admin/settings", "/admin/audit"]:
        assert client.get(url).status_code == 200, url

    # Legacy route cannot approve before a committee evaluation.
    response = csrf_request(client, "POST", "/admin/applications/1/decision",
                            data={"decision": "Approved", "comments": "Bypass attempt"}, follow_redirects=True)
    assert b"Coordinator Review Queue" in response.data
    assert db.get_application(1)["status"] == "Pending"
    member = db.create_user("Reviewer", "reviewer@example.test", "password123", "committee")
    review_id = db.get_committee_queue()[0]["review_id"]
    assert db.claim_application(review_id, member)
    db.submit_committee_review(review_id, member, "Recommend Approval", "Complete", "Demo review.")
    url = f"/admin/reviews/{review_id}"
    response = csrf_request(client, "POST", url, data={"decision": "Approved", "comments": ""}, follow_redirects=True)
    assert b"Decision remarks are required" in response.data
    response = csrf_request(client, "POST", url,
                            data={"decision": "Approved", "comments": "Meets all requirements."}, follow_redirects=True)
    assert b"Application successfully approved" in response.data
    assert db.get_application(1)["status"] == "Approved"

    audit = client.get("/admin/audit")
    assert b"Meets all requirements." in audit.data and b"Coordinator" in audit.data
    assert len(db.get_audit_logs()) == 1

    # Approved applications are locked for the applicant
    csrf_request(client, "POST", "/logout")
    csrf_request(client, "POST", "/login", data={"email": "ana@example.com", "password": "password123"})
    response = client.get("/apply", follow_redirects=True)
    assert b"can no longer be edited" in response.data


def test_cannot_approve_unqualified_applicant(client):
    register_and_login(client)
    csrf_request(client, "POST", "/apply", data=application_with_documents(gwa="4.0"))
    csrf_request(client, "POST", "/logout")
    make_admin_client(client)
    member = db.create_user("Reviewer", "reviewer@example.test", "password123", "committee")
    review_id = db.get_committee_queue()[0]["review_id"]
    assert db.claim_application(review_id, member)
    db.submit_committee_review(review_id, member, "Recommend Rejection", "Complete", "Ineligible.")
    response = csrf_request(client, "POST", f"/admin/reviews/{review_id}",
                            data={"decision": "Approved", "comments": "Please approve"}, follow_redirects=True)
    assert b"does not meet" in response.data
    assert db.get_application(1)["workflow_status"] == "Awaiting Coordinator Decision"
    assert db.get_audit_logs() == []


def test_changing_criteria_re_evaluates_applicants(client):
    register_and_login(client)
    csrf_request(client, "POST", "/apply", data=application_with_documents())
    csrf_request(client, "POST", "/logout")
    make_admin_client(client)
    csrf_request(client, "POST", "/admin/settings", data={"scholarship_type": "standard", "max_gwa": "1.25",
                                         "max_income": "250000", "required_residency": "",
                                         "academic_weight": "60", "financial_weight": "40"})
    page = client.get("/admin/rankings")
    assert b"Not qualified (1)" in page.data


def test_missing_page_shows_404(client):
    assert client.get("/no-such-page").status_code == 404


def test_application_requires_all_five_supporting_documents(client):
    register_and_login(client)
    response = csrf_request(client, "POST", "/apply", data=APPLICATION)
    assert response.status_code == 200
    assert b"This supporting document is required" in response.data
    assert db.get_all_applications() == []


def test_applicant_can_upload_and_download_own_supporting_documents(client):
    register_and_login(client)
    response = csrf_request(
        client, "POST", "/apply",
        data=application_with_documents(), follow_redirects=True
    )
    assert b"Application submitted successfully" in response.data

    application = db.get_application_by_user(
        db.get_user_by_email("ana@example.com")["id"]
    )
    documents = db.get_application_documents(application["id"])
    assert len(documents) == 5
    assert all(item["status"] == "Pending Review" for item in documents)

    download_url = f"/documents/{documents[0]['id']}/download"
    own_download = client.get(download_url)
    assert own_download.status_code == 200
    assert own_download.data.startswith(b"%PDF-")

    # Another applicant must not be able to download the first applicant's file.
    csrf_request(client, "POST", "/logout")
    db.create_user("Other Applicant", "other@example.com", "password123", "applicant")
    csrf_request(client, "POST", "/login",
                 data={"email": "other@example.com", "password": "password123"})
    assert client.get(download_url).status_code == 404


def test_application_rejects_fake_pdf_extension(client):
    import io
    register_and_login(client)
    data = application_with_documents()
    data["document_certificate_registration"] = (
        io.BytesIO(b"not a real pdf"), "fake.pdf"
    )
    response = csrf_request(client, "POST", "/apply", data=data)
    assert b"file content does not match its extension" in response.data
    assert db.get_all_applications() == []
