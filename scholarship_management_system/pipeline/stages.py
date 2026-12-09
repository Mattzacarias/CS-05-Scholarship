
"""Scholarship screening pipeline stages (OOP + inheritance + polymorphism)."""

from abc import ABC, abstractmethod
from app_context import evaluate_saved_application

import scoring
import database as db


class PipelineStage(ABC):

    name = "Base stage"

    @abstractmethod
    def run(self, records, context):
        raise NotImplementedError


class AcquireStage(PipelineStage):

    name = "Acquire"

    def run(self, records, context):
        return list(records)


class ValidateStage(PipelineStage):

    name = "Validate"

    def run(self, records, context):

        valid = []
        errors = []

        required = (
            "full_name",
            "email",
            "gwa",
            "annual_income",
            "address"
        )

        for row in records:

            if not all(
                row.get(key) not in (None, "")
                for key in required
            ):

                errors.append({
                    "id": row.get("id"),
                    "error": "Required application field is missing."
                })

                continue

            try:

                scoring.validate_gwa(row["gwa"])
                scoring.validate_income(row["annual_income"])

                valid.append(row)

            except (TypeError, ValueError) as exc:

                errors.append({
                    "id": row.get("id"),
                    "error": str(exc)
                })

        context["errors"] = errors

        return valid


class CleanStage(PipelineStage):

    name = "Clean / preprocess"

    def run(self, records, context):

        seen = set()
        cleaned = []

        for row in records:

            email = str(row["email"]).strip().lower()

            if email in seen:
                continue

            seen.add(email)

            item = dict(row)

            item["full_name"] = " ".join(
                str(item["full_name"]).split()
            )

            item["email"] = email

            item["gwa"] = round(
                float(item["gwa"]), 2
            )

            item["annual_income"] = round(
                float(item["annual_income"]), 2
            )

            cleaned.append(item)

        context["duplicate_count"] = (
            len(records) - len(cleaned)
        )

        return cleaned



class ProcessStage(PipelineStage):

    name = "Process / eligibility and ranking"

    def run(self, records, context):

        criteria = context["criteria"]

        use_snapshots = context.get(
            "use_saved_evaluations", False
        )

        results = [
            evaluate_saved_application(
                row,
                criteria,
                use_snapshots=use_snapshots
            )
            for row in records
        ]

        # Rank all qualified applicants with comparable scores.

        ranked = scoring.rank_applicants(results)

        # Preserve applicants excluded from the current ranking.

        unranked = [
            item for item in results
            if "rank" not in item
        ]

        context["qualified_count"] = sum(
            1 for item in results
            if item["eligible"]
        )

        context["ranked_count"] = len(ranked)

        context["finalized_count"] = sum(
            1 for item in results
            if item["status"] in ("Approved", "Rejected")
        )

        return ranked + unranked



class StoreStage(PipelineStage):

    name = "Store"

    def run(self, records, context):

        db.save_processed_results(records)

        context["stored_records"] = len(records)

        return records


class ServeStage(PipelineStage):

    name = "Serve / visualize"

    def run(self, records, context):

        context["qualified_count"] = sum(
            1 for row in records
            if row["eligible"]
        )

        return records


# Recursion: flatten nested validation errors.

def flatten_errors(items):

    flattened = []

    for item in items:

        if isinstance(item, list):

            flattened.extend(
                flatten_errors(item)
            )

        else:

            flattened.append(item)

    return flattened
