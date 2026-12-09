"""Tests for the weighted scoring system and the applicant ranking."""
from models import Applicant, ScholarshipCriteria
from scoring import (calculate_academic_score, calculate_financial_score,
                     calculate_total_score, evaluate_application, rank_applicants,
                     build_dashboard_stats)


def criteria(academic=60, financial=40):
    return ScholarshipCriteria(max_gwa=2.0, max_income=250000, required_residency="",
                               academic_weight=academic, financial_weight=financial)


def applicant(name, gwa, income, status="Pending"):
    return Applicant(name, name.lower() + "@example.com", "09171234567", "Pampanga",
                     "BS IT", "2nd Year", gwa, income, status=status)


def test_academic_score_scale():
    assert calculate_academic_score(1.0) == 100
    assert calculate_academic_score(3.0) == 50
    assert calculate_academic_score(5.0) == 0


def test_financial_score_scale():
    assert calculate_financial_score(0, 250000) == 100
    assert calculate_financial_score(125000, 250000) == 50
    assert calculate_financial_score(250000, 250000) == 0
    assert calculate_financial_score(100, 0) == 0.0  # no valid limit -> safe zero


def test_total_score_uses_60_40_weights():
    # academic 75 * 0.6 = 45, financial 50 * 0.4 = 20  ->  65
    assert calculate_total_score(2.0, 125000, criteria()) == 65.0


def test_total_score_with_custom_weights():
    # academic 75 * 0.8 = 60, financial 50 * 0.2 = 10  ->  70
    assert calculate_total_score(2.0, 125000, criteria(80, 20)) == 70.0


def test_perfect_applicant_gets_100():
    assert calculate_total_score(1.0, 0, criteria()) == 100.0


def test_evaluate_application_returns_dictionary():
    result = evaluate_application(applicant("Ana", 1.5, 100000), criteria())
    assert result["eligible"] is True
    assert result["total_score"] > 0
    assert result["full_name"] == "Ana"


def test_not_eligible_applicant_scores_zero():
    result = evaluate_application(applicant("Ben", 3.5, 100000), criteria())
    assert result["eligible"] is False
    assert result["total_score"] == 0.0 and result["reasons"]


def test_ranking_sorts_highest_score_first():
    people = [applicant("Low", 2.0, 240000), applicant("High", 1.0, 10000), applicant("Mid", 1.5, 120000)]
    ranked = rank_applicants([evaluate_application(p, criteria()) for p in people])
    assert [r["full_name"] for r in ranked] == ["High", "Mid", "Low"]
    assert [r["rank"] for r in ranked] == [1, 2, 3]


def test_ranking_leaves_out_not_qualified():
    people = [applicant("Good", 1.5, 100000), applicant("Bad", 4.0, 100000)]
    ranked = rank_applicants([evaluate_application(p, criteria()) for p in people])
    assert [r["full_name"] for r in ranked] == ["Good"]


def test_ranking_breaks_ties_with_better_gwa():
    # Same total score: 1.0/income 250000 -> 60 ; 2.0 (75*0.6=45) vs ... build exact tie with weights 100/0
    c = criteria(100, 0)
    a = evaluate_application(applicant("SameGwaLowIncome", 1.5, 10000), c)
    b = evaluate_application(applicant("SameGwaHighIncome", 1.5, 200000), c)
    ranked = rank_applicants([b, a])
    assert ranked[0]["full_name"] == "SameGwaLowIncome"


def test_ranking_empty_list():
    assert rank_applicants([]) == []


def test_dashboard_stats():
    c = criteria()
    results = [
        evaluate_application(applicant("A", 1.5, 100000, "Approved"), c),
        evaluate_application(applicant("B", 1.5, 100000, "Rejected"), c),
        evaluate_application(applicant("C", 4.5, 100000, "Pending"), c),
        evaluate_application(applicant("D", 1.2, 90000, "For Review"), c),
    ]
    stats = build_dashboard_stats(results)
    assert stats == {"total": 4, "qualified": 3, "not_qualified": 1,
                     "approved": 1, "rejected": 1, "pending": 2}



def test_ranking_excludes_unqualified_active_applicant():

    record = {
        "full_name": "Unqualified Applicant",
        "eligible": False,
        "status": "Pending",
        "total_score": 0.0,
        "gwa": 3.0,
        "annual_income": 50000
    }

    assert rank_applicants([record]) == []



def test_ranking_includes_qualified_finalized_applicants():

    c = criteria()

    results = [
        evaluate_application(
            applicant("Approved", 1.0, 10000, "Approved"), c
        ),
        evaluate_application(
            applicant("Rejected", 1.25, 20000, "Rejected"), c
        ),
        evaluate_application(
            applicant("Pending", 1.5, 50000, "Pending"), c
        )
    ]

    ranked = rank_applicants(results)

    assert len(ranked) == 3

    assert ranked[0]["status"] == "Approved"
    assert ranked[0]["rank"] == 1

    assert ranked[1]["status"] == "Rejected"
    assert ranked[1]["rank"] == 2

    assert ranked[2]["rank"] == 3


def test_ranking_excludes_different_criteria():

    c = criteria()

    historical = evaluate_application(
        applicant("Historical", 1.0, 10000, "Approved"), c
    )

    historical["ranking_comparable"] = False
    historical["rank"] = 1

    active = evaluate_application(
        applicant("Active", 1.5, 50000, "Pending"), c
    )

    ranked = rank_applicants([historical, active])

    assert len(ranked) == 1
    assert ranked[0]["full_name"] == "Active"
    assert ranked[0]["rank"] == 1
    assert "rank" not in historical
