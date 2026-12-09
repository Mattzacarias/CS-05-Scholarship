"""
scoring.py - Validation, eligibility evaluation, weighted scoring and ranking.

PYTHON CONCEPTS DEMONSTRATED IN THIS FILE
  * Functions            : every validator and calculator is a small function
  * Selection statements : if / elif / else inside the validators
  * Exception handling   : validators raise ValueError; safe_validate() catches it with try/except
  * Dictionaries         : form data, errors and results are dictionaries
  * Sorting              : rank_applicants() uses Python's sorted()
"""
import math

YEAR_LEVELS = ["1st Year", "2nd Year", "3rd Year", "4th Year", "5th Year"]
DECISIONS = ["Approved", "Rejected", "For Review"]
SCHOLARSHIP_TYPES = ["standard", "academic", "financial"]


# ---------------------------------------------------------------- validation
def parse_number(text, label):
    """Turn text into a number or raise ValueError with a friendly message."""
    cleaned = str(text).strip().replace(",", "").replace("\u20b1", "")
    if cleaned == "":
        raise ValueError("%s is required." % label)
    try:
        value = float(cleaned)
    except ValueError:
        raise ValueError("%s must be a number." % label)
    if not math.isfinite(value):
        raise ValueError("%s must be a real number." % label)
    return value


def validate_gwa(text):
    """GWA must be between 1.0 and 5.0 (Philippine grading scale)."""
    value = parse_number(text, "GWA")
    if value < 1.0:
        raise ValueError("GWA cannot be lower than 1.0.")
    elif value > 5.0:
        raise ValueError("GWA cannot be higher than 5.0.")
    return round(value, 2)


def validate_income(text):
    """Annual family income must be zero or more and realistic."""
    value = parse_number(text, "Annual family income")
    if value < 0:
        raise ValueError("Annual family income cannot be negative.")
    elif value > 100000000:
        raise ValueError("Annual family income is unrealistically large.")
    return round(value, 2)


def validate_residency(text):
    """Address / residency must be filled in with a real address."""
    cleaned = str(text).strip()
    if cleaned == "":
        raise ValueError("Address / residency is required.")
    elif len(cleaned) < 5:
        raise ValueError("Please enter a more complete address (at least 5 characters).")
    return cleaned


def validate_full_name(text):
    cleaned = " ".join(str(text).split())
    if len(cleaned) < 2:
        raise ValueError("Full name is required.")
    for character in cleaned:
        if character.isdigit():
            raise ValueError("Full name should not contain numbers.")
    return cleaned


def validate_email(text):
    cleaned = str(text).strip().lower()
    if cleaned == "":
        raise ValueError("Email address is required.")
    if " " in cleaned or cleaned.count("@") != 1:
        raise ValueError("Please enter a valid email address.")
    name_part, domain_part = cleaned.split("@")
    if name_part == "" or "." not in domain_part or domain_part.startswith(".") or domain_part.endswith("."):
        raise ValueError("Please enter a valid email address.")
    return cleaned


def validate_contact_number(text):
    cleaned = str(text)

    if not cleaned.isascii() or not cleaned.isdigit():
        raise ValueError("Contact number must contain numbers only.")

    if len(cleaned) != 11:
        raise ValueError("Contact number must contain exactly 11 digits.")

    if not cleaned.startswith("09"):
        raise ValueError("Contact number must start with 09.")

    return cleaned


def validate_course(text):
    cleaned = " ".join(str(text).split())
    if cleaned == "":
        raise ValueError("Course or program is required.")
    return cleaned


def validate_year_level(text):
    if text not in YEAR_LEVELS:
        raise ValueError("Please choose a year level from the list.")
    return text


def validate_password(text):
    if len(text) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    return text


def safe_validate(errors, field, validator, value):
    """
    EXCEPTION HANDLING: run a validator. If it raises ValueError, save the
    message in the errors dictionary instead of crashing the website.
    """
    try:
        return validator(value)
    except ValueError as error:
        errors[field] = str(error)
        return None


def validate_application(form):
    """Validate the whole application form. Returns (clean_data, errors) dictionaries."""
    errors = {}
    clean = {
        "full_name": safe_validate(errors, "full_name", validate_full_name, form.get("full_name", "")),
        "email": safe_validate(errors, "email", validate_email, form.get("email", "")),
        "contact_number": safe_validate(errors, "contact_number", validate_contact_number, form.get("contact_number", "")),
        "address": safe_validate(errors, "address", validate_residency, form.get("address", "")),
        "course": safe_validate(errors, "course", validate_course, form.get("course", "")),
        "year_level": safe_validate(errors, "year_level", validate_year_level, form.get("year_level", "")),
        "gwa": safe_validate(errors, "gwa", validate_gwa, form.get("gwa", "")),
        "annual_income": safe_validate(errors, "annual_income", validate_income, form.get("annual_income", "")),

    }

        # Verify PSGC selections when provided.
    province_code = form.get("psgc_province_code", "")
    city_code = form.get("psgc_city_code", "")
    barangay_code = form.get("psgc_barangay_code", "")

    location_codes = [
        province_code,
        city_code,
        barangay_code
    ]

    if "address" not in errors and any(location_codes):

        if not all(location_codes):

            errors["address"] = (
                "Please complete the province, city, "
                "and barangay selections."
            )

        else:

            from services.psgc import (
                verify_address_location,
                PSGCServiceError
            )

            try:

                verify_address_location(
                    province_code,
                    city_code,
                    barangay_code,
                    clean["address"]
                )

            except ValueError as error:

                errors["address"] = str(error)

            except PSGCServiceError:

                errors["address"] = (
                    "The location directory is unavailable. "
                    "Please try again or reload the form "
                    "and enter your address manually."
                )

    return clean, errors


def validate_settings(form):
    """Validate the scholarship criteria form. Returns (clean_settings, errors)."""
    errors = {}
    clean = {}

    kind = form.get("scholarship_type", "")
    if kind in SCHOLARSHIP_TYPES:
        clean["scholarship_type"] = kind
    else:
        errors["scholarship_type"] = "Please choose a scholarship type."

    clean["max_gwa"] = safe_validate(errors, "max_gwa", validate_gwa, form.get("max_gwa", ""))
    clean["max_income"] = safe_validate(errors, "max_income", validate_income, form.get("max_income", ""))
    clean["required_residency"] = " ".join(form.get("required_residency", "").split())

    clean["academic_weight"] = safe_validate(errors, "academic_weight", validate_weight, form.get("academic_weight", ""))
    clean["financial_weight"] = safe_validate(errors, "financial_weight", validate_weight, form.get("financial_weight", ""))

    if "academic_weight" not in errors and "financial_weight" not in errors:
        if abs(clean["academic_weight"] + clean["financial_weight"] - 100) > 0.01:
            errors["academic_weight"] = "The two weights must add up to exactly 100%."
    return clean, errors


def validate_weight(text):
    value = parse_number(text, "Weight")
    if value < 0 or value > 100:
        raise ValueError("Weight must be between 0 and 100.")
    return value


# ------------------------------------------------------------------- scoring
def calculate_academic_score(gwa):
    """Convert GWA (1.0 best ... 5.0 worst) into a 0-100 academic score."""
    score = (5.0 - gwa) / 4.0 * 100
    return round(max(0.0, min(100.0, score)), 2)


def calculate_financial_score(income, max_income):
    """Lower income = higher financial need. Income of 0 gives 100, the limit gives 0."""
    if max_income <= 0:
        return 0.0
    score = (1 - income / max_income) * 100
    return round(max(0.0, min(100.0, score)), 2)


def calculate_total_score(gwa, income, criteria):
    """Weighted total, e.g. 60% academic + 40% financial (weights come from the criteria)."""
    academic = calculate_academic_score(gwa)
    financial = calculate_financial_score(income, criteria.effective_max_income())
    total = (academic * criteria.academic_weight / 100
             + financial * criteria.financial_weight / 100)
    return round(total, 2)


# ---------------------------------------------------------- evaluate / rank
def evaluate_application(applicant, criteria):
    """
    Combine eligibility + scores into one DICTIONARY (the applicant's data
    plus eligible, reasons, academic_score, financial_score and total_score).
    """
    eligible, reasons = criteria.check_eligibility(applicant)
    result = applicant.to_dict()
    result["eligible"] = eligible
    result["reasons"] = reasons
    if eligible:
        result["academic_score"] = calculate_academic_score(applicant.gwa)
        result["financial_score"] = calculate_financial_score(
            applicant.annual_income, criteria.effective_max_income())
        result["total_score"] = calculate_total_score(
            applicant.gwa, applicant.annual_income, criteria)
    else:
        result["academic_score"] = 0.0
        result["financial_score"] = 0.0
        result["total_score"] = 0.0
    return result




def rank_applicants(results):
    """Rank qualified applicants using comparable evaluations."""

    # Remove previous ranking positions.
    for item in results:
        item.pop("rank", None)

    qualified = [
        item for item in results
        if item["eligible"]
        and item.get("ranking_comparable", True)
    ]

    ranked = sorted(
        qualified,
        key=lambda item: (
            -item["total_score"],
            item["gwa"],
            item["annual_income"]
        )
    )

    for position, item in enumerate(ranked, start=1):
        item["rank"] = position

    return ranked


def build_dashboard_stats(results):
    """Count the numbers shown in the dashboard cards (returns a dictionary)."""
    stats = {"total": len(results), "qualified": 0, "not_qualified": 0,
             "approved": 0, "rejected": 0, "pending": 0}
    for item in results:
        if item["eligible"]:
            stats["qualified"] += 1
        else:
            stats["not_qualified"] += 1
        if item["status"] == "Approved":
            stats["approved"] += 1
        elif item["status"] == "Rejected":
            stats["rejected"] += 1
        else:
            stats["pending"] += 1  # Pending or For Review
    return stats
