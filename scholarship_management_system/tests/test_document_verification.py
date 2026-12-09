
import pytest
import database as db


@pytest.fixture
def review_setup(tmp_path, monkeypatch):

    monkeypatch.setenv(
        "DATABASE_PATH",
        str(tmp_path / "document_test.db")
    )

    db.init_db()

    applicant_id = db.create_user(
        "Test Applicant",
        "document@example.com",
        "password123",
        "applicant"
    )

    member_id = db.create_user(
        "Test Reviewer",
        "reviewer@example.com",
        "password123",
        "committee"
    )

    coordinator_id = db.create_user(
        "Test Coordinator",
        "coordinator@example.com",
        "password123",
        "admin"
    )

    db.save_application(applicant_id, {
        "full_name": "Test Applicant",
        "email": "document@example.com",
        "contact_number": "09171234567",
        "address": "Lingayen, Pangasinan",
        "course": "BS IT",
        "year_level": "4th Year",
        "gwa": 1.25,
        "annual_income": 50000
    })

    application = db.get_application_by_user(
        applicant_id
    )

    queue = db.get_committee_queue(member_id)

    review_id = queue[0]["review_id"]

    assert db.claim_application(
        review_id,
        member_id
    )

    return (
        application["id"],
        review_id,
        member_id,
        coordinator_id
    )


# =====================================================
# DOCUMENT VERIFICATION TESTS
# =====================================================

@pytest.mark.parametrize(
    "document_status",
    ["Incomplete", "Not Verified"]
)
def test_committee_cannot_recommend_approval(
    review_setup,
    document_status
):

    application_id, review_id, member_id, _ = review_setup

    with pytest.raises(ValueError, match="documents"):

        db.submit_committee_review(
            review_id,
            member_id,
            "Recommend Approval",
            document_status,
            "Test evaluation."
        )

    assert db.get_application(
        application_id
    )["workflow_status"] == "Under Committee Review"


@pytest.mark.parametrize(
    "document_status",
    ["Incomplete", "Not Verified"]
)
def test_coordinator_cannot_approve(
    review_setup,
    document_status
):

    application_id, review_id, member_id, coordinator_id = review_setup

    db.submit_committee_review(
        review_id,
        member_id,
        "Recommend Rejection",
        document_status,
        "Documents require additional verification."
    )

    with pytest.raises(ValueError, match="documents"):

        db.record_decision(
            application_id,
            "Approved",
            coordinator_id,
            "Test Coordinator",
            "Attempted approval."
        )

    assert db.get_application(
        application_id
    )["workflow_status"] == "Awaiting Coordinator Decision"


def test_complete_documents_allow_approval(review_setup):

    application_id, review_id, member_id, coordinator_id = review_setup

    db.submit_committee_review(
        review_id,
        member_id,
        "Recommend Approval",
        "Complete",
        "All documents verified."
    )

    db.record_decision(
        application_id,
        "Approved",
        coordinator_id,
        "Test Coordinator",
        "All requirements satisfied."
    )

    assert db.get_application(
        application_id
    )["status"] == "Approved"


def test_incomplete_documents_allow_return(review_setup):

    application_id, review_id, member_id, coordinator_id = review_setup

    db.submit_committee_review(
        review_id,
        member_id,
        "Recommend Rejection",
        "Incomplete",
        "Missing required documents."
    )

    db.record_decision(
        application_id,
        "Returned",
        coordinator_id,
        "Test Coordinator",
        "Verify the missing documents."
    )

    assert db.get_application(
        application_id
    )["workflow_status"] == "Submitted"


# =====================================================
# FINAL EVALUATION SNAPSHOT TESTS
# =====================================================

@pytest.mark.parametrize(
    "decision",
    ["Approved", "Rejected"]
)
def test_final_snapshot_preserved_after_settings_change(
    review_setup,
    decision
):

    application_id, review_id, member_id, coordinator_id = review_setup

    db.submit_committee_review(
        review_id,
        member_id,
        "Recommend Approval",
        "Complete",
        "Applicant meets the requirements."
    )

    db.record_decision(
        application_id,
        decision,
        coordinator_id,
        "Test Coordinator",
        "Final decision recorded."
    )

    original_snapshot = db.get_final_evaluation_snapshot(
        application_id
    )

    assert original_snapshot is not None
    assert original_snapshot["decision"] == decision
    assert original_snapshot["eligible"] is True

    # Change scholarship requirements.
    settings = dict(db.get_settings())

    settings["scholarship_type"] = "standard"
    settings["max_gwa"] = 1.00

    db.save_settings(settings)

    updated_snapshot = db.get_final_evaluation_snapshot(
        application_id
    )

    # Historical evaluation must remain unchanged.
    assert updated_snapshot == original_snapshot

    assert db.get_application(
        application_id
    )["status"] == decision


def test_returned_application_has_no_final_snapshot(
    review_setup
):

    application_id, review_id, member_id, coordinator_id = review_setup

    db.submit_committee_review(
        review_id,
        member_id,
        "Recommend Rejection",
        "Incomplete",
        "Additional verification required."
    )

    db.record_decision(
        application_id,
        "Returned",
        coordinator_id,
        "Test Coordinator",
        "Return for re-evaluation."
    )

    snapshot = db.get_final_evaluation_snapshot(
        application_id
    )

    assert snapshot is None


def test_active_application_has_no_final_snapshot(
    review_setup
):

    application_id, _, _, _ = review_setup

    assert db.get_final_evaluation_snapshot(
        application_id
    ) is None



@pytest.mark.parametrize(
    "decision",
    ["Approved", "Rejected"]
)
def test_pipeline_preserves_final_evaluation(
    review_setup,
    decision
):

    from pipeline.run import run_pipeline

    application_id, review_id, member_id, coordinator_id = review_setup

    db.submit_committee_review(
        review_id,
        member_id,
        "Recommend Approval",
        "Complete",
        "All requirements satisfied."
    )

    db.record_decision(
        application_id,
        decision,
        coordinator_id,
        "Test Coordinator",
        "Final decision recorded."
    )

    original = db.get_final_evaluation_snapshot(
        application_id
    )

    assert original is not None

    # Change the current scholarship requirements.

    settings = dict(db.get_settings())

    settings["scholarship_type"] = "standard"
    settings["max_gwa"] = 1.00

    db.save_settings(settings)

    # Run the actual database pipeline.

    report = run_pipeline()

    assert report["status"] == "done"

    records = db.get_processed_results()

    processed = next(
        row for row in records
        if row["application_id"] == application_id
    )

    # Historical evaluation must remain unchanged.

    assert bool(processed["eligible"]) == original["eligible"]

    assert processed["academic_score"] == original["academic_score"]

    assert processed["financial_score"] == original["financial_score"]

    assert processed["total_score"] == original["total_score"]

    assert processed["reasons"] == original["reasons"]

    # Finalized applications must not receive a new rank.

    assert processed["rank_position"] is None

    assert db.get_final_evaluation_snapshot(
        application_id
    ) == original



@pytest.mark.parametrize(
    "decision",
    ["Approved", "Rejected"]
)
def test_pipeline_ranks_comparable_finalized_applicant(
    review_setup,
    decision
):

    from pipeline.run import run_pipeline

    application_id, review_id, member_id, coordinator_id = review_setup

    db.submit_committee_review(
        review_id,
        member_id,
        "Recommend Approval",
        "Complete",
        "Requirements satisfied."
    )

    db.record_decision(
        application_id,
        decision,
        coordinator_id,
        "Test Coordinator",
        "Final decision recorded."
    )

    # No changes to scholarship criteria.

    report = run_pipeline()

    assert report["status"] == "done"

    processed = next(
        row for row in db.get_processed_results()
        if row["application_id"] == application_id
    )

    assert bool(processed["eligible"]) is True
    assert processed["rank_position"] == 1
