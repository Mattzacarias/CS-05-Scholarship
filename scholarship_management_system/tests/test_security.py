"""Security regression tests: real CSRF tokens and isolated synthetic records."""
import re
import pytest
import database as db
from tests.csrf_helpers import csrf_request

PASSWORD = "TestOnlyPassword123!"
DATA = dict(full_name="Test Applicant", email="owner@example.test",
            contact_number="09171234567", address="Lingayen, Pangasinan",
            course="BS Information Technology", year_level="2nd Year",
            gwa="1.5", annual_income="50000")


def user(role, email):
    return db.create_user("Test " + role.title(), email, PASSWORD, role)


def login(client, email):
    response = csrf_request(client, "POST", "/login", data={"email": email, "password": PASSWORD})
    assert response.status_code == 302


def switch(client, email):
    assert csrf_request(client, "POST", "/logout").status_code == 302
    login(client, email)


def test_form_token_login_rotation_and_cookie_flags(client):
    owner = user("applicant", DATA["email"])
    page = client.get("/login")
    token = re.search(rb'name="csrf_token" value="([a-f0-9]+)"', page.data).group(1).decode()
    credentials = {"email": DATA["email"], "password": PASSWORD}
    assert client.post("/login", data=credentials).status_code == 403
    assert client.post("/login", data=dict(credentials, csrf_token="wrong")).status_code == 403
    response = client.post("/login", data=dict(credentials, csrf_token=token))
    assert response.status_code == 302
    cookie = response.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert "dev-only-secret-change-me" != client.application.secret_key
    with client.session_transaction() as state:
        assert state["user_id"] == owner and state.permanent
    assert client.post("/logout", data={"csrf_token": token}).status_code == 403
    assert csrf_request(client, "POST", "/logout").status_code == 302
    assert client.get("/api/applications").status_code == 401


def test_registration_and_api_tokens(client):
    assert client.post("/register", data={}).status_code == 403
    assert client.post("/api/applications", json=DATA).status_code == 401
    owner = user("applicant", DATA["email"])
    login(client, DATA["email"])
    assert client.post("/apply", data=DATA).status_code == 403
    assert client.post("/api/applications", json=DATA).status_code == 403
    assert client.post("/api/applications", json=DATA, headers={"X-CSRF-Token":"wrong"}).status_code == 403
    assert db.get_application_by_user(owner) is None
    response = csrf_request(client, "POST", "/api/applications", json=DATA)
    assert response.status_code == 201, response.get_data(as_text=True)
    aid = response.get_json()["id"]
    assert db.get_committee_queue()[0]["application_id"] == aid
    assert csrf_request(client, "POST", "/api/applications", json=DATA).status_code == 200
    assert "decision_note" not in response.get_json()["data"]
    assert "no-store" in client.get("/api/applications").headers["Cache-Control"]


def test_api_ownership_delete_lock_and_return_privacy(client):
    owner = user("applicant", DATA["email"])
    outsider = user("applicant", "other@example.test")
    member = user("committee", "reviewer@example.test")
    admin = user("admin", "admin@example.test")
    aid = db.save_application(owner, DATA)
    rid = db.get_committee_queue()[0]["review_id"]
    login(client, "other@example.test")
    assert client.get(f"/api/applications/{aid}").status_code == 403
    assert csrf_request(client, "PUT", f"/api/applications/{aid}", json=DATA).status_code == 403
    assert csrf_request(client, "DELETE", f"/api/applications/{aid}").status_code == 403
    assert db.claim_application(rid, member)
    switch(client, DATA["email"])
    assert csrf_request(client, "POST", "/api/applications", json=DATA).status_code == 409
    assert client.get("/apply").status_code == 302
    db.submit_committee_review(rid, member, "Recommend Approval", "Complete", "Demo evaluation")
    db.record_decision(aid, "Returned", admin, "Coordinator", "Internal return instruction", expected_review_id=rid)
    assert "decision_note" not in client.get(f"/api/applications/{aid}").get_json()["data"]
    assert "decision_note" not in client.get("/api/applications").get_json()["data"][0]
    assert b"Internal return instruction" not in client.get("/applicant").data
    assert csrf_request(client, "POST", "/api/applications", json=DATA).status_code == 409
    switch(client, "admin@example.test")
    assert client.get(f"/api/applications/{aid}").get_json()["data"]["decision_note"] == "Internal return instruction"
    assert client.delete(f"/api/applications/{aid}").status_code == 403
    assert csrf_request(client, "DELETE", f"/api/applications/{aid}").status_code == 409
    assert csrf_request(client, "PUT", f"/api/applications/{aid}", json=DATA).status_code == 409
    with pytest.raises(ValueError, match="Permanent deletion"):
        db.delete_application(aid)
    assert db.get_application(aid) and db.get_audit_logs(aid)


def test_conflict_claim_release_and_submit(client):
    owner = user("applicant", DATA["email"])
    member = user("committee", "reviewer@example.test")
    other = user("committee", "second@example.test")
    aid = db.save_application(owner, DATA)
    rid = db.get_committee_queue()[0]["review_id"]
    assert db.claim_application(rid, member)
    db.register_committee_conflict(member, owner, "Same person (synthetic test).")
    assert db.get_assigned_review(rid, member) is None
    with pytest.raises(ValueError, match="Conflict of interest"):
        db.submit_committee_review(rid, member, "Recommend Approval", "Complete", "Test")
    login(client, "reviewer@example.test")
    assert client.get(f"/committee/reviews/{rid}").status_code == 302
    assert client.post(f"/committee/reviews/{rid}/release").status_code == 403
    assert csrf_request(client, "POST", f"/committee/reviews/{rid}/release").status_code == 302
    assert not db.claim_application(rid, member)
    assert db.get_committee_queue(member) == []
    assert db.get_committee_queue(other)[0]["review_id"] == rid
    assert db.claim_application(rid, other)
    assert db.get_assigned_review(rid, other)
    assert not db.claim_application(rid, member)


def test_late_conflict_and_stale_decision(client):
    owner = user("applicant", DATA["email"])
    member = user("committee", "reviewer@example.test")
    other = user("committee", "second@example.test")
    admin = user("admin", "admin@example.test")
    aid = db.save_application(owner, DATA)
    rid = db.get_committee_queue()[0]["review_id"]
    assert db.claim_application(rid, member)
    db.submit_committee_review(rid, member, "Recommend Approval", "Complete", "Test")
    db.register_committee_conflict(member, owner, "Late declaration")
    with pytest.raises(ValueError, match="Conflict of interest"):
        db.record_decision(aid, "Approved", admin, "Coordinator", "Test", expected_review_id=rid)
    db.record_decision(aid, "Returned", admin, "Coordinator", "Independent review required", expected_review_id=rid)
    new = db.get_committee_queue()[0]["review_id"]
    assert db.claim_application(new, other)
    db.submit_committee_review(new, other, "Recommend Approval", "Complete", "Independent review")
    with pytest.raises(ValueError, match="cycle has changed"):
        db.record_decision(aid, "Approved", admin, "Coordinator", "Stale form", expected_review_id=rid)
    db.record_decision(aid, "Approved", admin, "Coordinator", "Test", expected_review_id=new)
    assert db.get_application(aid)["status"] == "Approved"
    assert not db.run_query("PRAGMA foreign_key_check", fetch="all")


def test_pipeline_get_does_not_run_and_post_requires_token(client):
    user("admin", "admin@example.test")
    login(client, "admin@example.test")
    assert db.get_latest_pipeline_run() is None
    assert client.get("/pipeline").status_code == 200
    assert db.get_latest_pipeline_run() is None
    assert client.post("/pipeline").status_code == 403
    assert client.post("/api/pipeline/run").status_code == 403
    assert db.get_latest_pipeline_run() is None
    assert csrf_request(client, "POST", "/pipeline").status_code == 302
    assert db.get_latest_pipeline_run()["status"] == "done"



def test_admin_conflict_registration(client):

    owner = user("applicant", "conflict-applicant@example.test")

    member = user("committee", "conflict-member@example.test")

    admin = user("admin", "conflict-admin@example.test")

    login(client, "conflict-admin@example.test")

    assert client.get("/admin/conflicts").status_code == 200

    payload = {
        "committee_member_id": member,
        "applicant_user_id": owner,
        "reason": "Declared family relationship."
    }

    # Requests without CSRF protection must fail.

    assert client.post(
        "/admin/conflicts",
        data=payload
    ).status_code == 403

    # Authorized registration must succeed.

    response = csrf_request(
        client,
        "POST",
        "/admin/conflicts",
        data=payload
    )

    assert response.status_code == 302

    conflicts = db.get_registered_conflicts()

    assert len(conflicts) == 1

    assert conflicts[0]["committee_member_id"] == member

    assert conflicts[0]["applicant_user_id"] == owner

    # Duplicate conflicts must not create another record.

    csrf_request(
        client,
        "POST",
        "/admin/conflicts",
        data=payload
    )

    assert len(db.get_registered_conflicts()) == 1

    # Verify the corresponding activity log.

    logs = db.run_query("""
        SELECT * FROM activity_logs
        WHERE actor_id = ?
        AND action = 'Conflict of Interest Registered'
    """, (admin,), fetch="all")

    assert len(logs) == 1


@pytest.mark.parametrize(
    "role",
    ["applicant", "committee"]
)
def test_conflict_page_requires_coordinator(client, role):

    email = f"{role}-conflict@example.test"

    user(role, email)

    login(client, email)

    assert client.get(
        "/admin/conflicts"
    ).status_code == 302

    response = csrf_request(
        client,
        "POST",
        "/admin/conflicts",
        data={
            "committee_member_id": 1,
            "applicant_user_id": 2,
            "reason": "Unauthorized registration."
        }
    )

    assert response.status_code == 302

    assert db.get_registered_conflicts() == []


def test_conflict_rejects_invalid_roles(client):

    owner = user("applicant", "invalid-owner@example.test")

    member = user("committee", "invalid-member@example.test")

    with pytest.raises(ValueError, match="Invalid committee"):

        db.register_committee_conflict(
            owner,
            member,
            "Invalid account roles."
        )

    assert db.get_registered_conflicts() == []
