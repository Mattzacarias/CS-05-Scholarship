
"""Shared application context and evaluation services."""

import database as db
import scoring

from models import Applicant, get_criteria


def get_current_criteria():
    return get_criteria(db.get_settings())


def evaluate_saved_application(
    row,
    criteria,
    *,
    use_snapshots=True
):
    """Preserve historical evaluations of finalized applications."""

    result = scoring.evaluate_application(
        Applicant.from_dict(row),
        criteria
    )

    result["evaluation_source"] = "current"
    result["evaluation_snapshot"] = None

    if (
        use_snapshots
        and row.get("status") in ("Approved", "Rejected")
    ):

        snapshot = db.get_final_evaluation_snapshot(
            row["id"]
        )

        if snapshot is not None:

            for field in (
                "eligible",
                "reasons",
                "academic_score",
                "financial_score",
                "total_score"
            ):
                result[field] = snapshot[field]

            result["evaluation_source"] = "finalized"
            result["evaluation_snapshot"] = snapshot

        else:

            result["evaluation_source"] = "legacy"

        # Check whether the saved evaluation is comparable
    # with the current scholarship criteria.

    result["ranking_comparable"] = True

    if result["evaluation_source"] == "finalized":

        result["ranking_comparable"] = (
            result["evaluation_snapshot"]["criteria"]
            == criteria.to_dict()
        )

    return result
