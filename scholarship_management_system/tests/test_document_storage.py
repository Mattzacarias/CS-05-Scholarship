import io
from types import SimpleNamespace

import pytest

import database as db
from document_storage import (
    DOCUMENT_TYPES, DocumentUploadError, aggregate_document_status,
    validate_document_upload
)


def uploaded_file(filename, contents):
    return SimpleNamespace(filename=filename, stream=io.BytesIO(contents))


def test_validate_pdf_upload():
    result = validate_document_upload(uploaded_file("grades.pdf", b"%PDF-1.7\nvalid test payload"))
    assert result["original_filename"] == "grades.pdf"
    assert result["mime_type"] == "application/pdf"
    assert result["file_size"] > 0


def test_rejects_disallowed_extension():
    with pytest.raises(DocumentUploadError, match="Only PDF"):
        validate_document_upload(uploaded_file("document.exe", b"MZ fake executable"))


def test_rejects_mismatched_file_signature():
    with pytest.raises(DocumentUploadError, match="does not match"):
        validate_document_upload(uploaded_file("proof.pdf", b"not a pdf file"))


def test_rejects_file_over_five_megabytes():
    with pytest.raises(DocumentUploadError, match="5 MB"):
        validate_document_upload(uploaded_file("large.pdf", b"%PDF-" + b"x" * (5 * 1024 * 1024)))


def test_aggregate_status_requires_all_five_verified():
    documents = [
        {"document_type": key, "status": "Verified"}
        for key in DOCUMENT_TYPES
    ]
    assert aggregate_document_status(documents) == "Complete"
    assert aggregate_document_status(documents[:-1]) == "Incomplete"
    documents[-1]["status"] = "Pending Review"
    assert aggregate_document_status(documents) == "Not Verified"
    documents[-1]["status"] = "Needs Correction"
    assert aggregate_document_status(documents) == "Incomplete"


@pytest.fixture
def document_database(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "documents.db"))
    db.init_db()
    applicant_id = db.create_user("Applicant", "doc-applicant@example.test", "password123", "applicant")
    reviewer_id = db.create_user("Reviewer", "doc-reviewer@example.test", "password123", "committee")
    db.save_application(applicant_id, {
        "full_name": "Applicant",
        "email": "doc-applicant@example.test",
        "contact_number": "09171234567",
        "address": "Lingayen, Pangasinan",
        "course": "BS IT",
        "year_level": "4th Year",
        "gwa": 1.25,
        "annual_income": 50000,
    })
    application = db.get_application_by_user(applicant_id)
    review_id = db.get_committee_queue(reviewer_id)[0]["review_id"]
    assert db.claim_application(review_id, reviewer_id)
    return applicant_id, reviewer_id, application["id"], review_id


def test_document_upsert_and_assigned_reviewer_verification(document_database):
    applicant_id, reviewer_id, application_id, review_id = document_database
    old_file = db.upsert_application_document(
        application_id, "certificate_registration", "cor.pdf", "stored-one.pdf",
        "application/pdf", 100, applicant_id
    )
    assert old_file is None

    document = db.get_application_documents(application_id)[0]
    assert document["status"] == "Pending Review"
    assert db.committee_can_access_documents(application_id, reviewer_id)

    db.update_application_document_review(
        document["id"], review_id, reviewer_id, "Verified", "Looks valid."
    )
    updated = db.get_application_document(document["id"])
    assert updated["status"] == "Verified"
    assert updated["reviewer_remarks"] == "Looks valid."

    replaced = db.upsert_application_document(
        application_id, "certificate_registration", "cor-new.pdf", "stored-two.pdf",
        "application/pdf", 120, applicant_id
    )
    assert replaced == "stored-one.pdf"
    updated = db.get_application_document(document["id"])
    assert updated["stored_filename"] == "stored-two.pdf"
    assert updated["status"] == "Pending Review"


def test_needs_correction_requires_reviewer_remark(document_database):
    applicant_id, reviewer_id, application_id, review_id = document_database
    db.upsert_application_document(
        application_id, "certificate_registration", "cor.pdf", "stored.pdf",
        "application/pdf", 100, applicant_id
    )
    document = db.get_application_documents(application_id)[0]
    with pytest.raises(ValueError, match="remark"):
        db.update_application_document_review(
            document["id"], review_id, reviewer_id, "Needs Correction", ""
        )
