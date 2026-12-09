"""Tests for eligibility checking and input validation."""
import pytest

from models import (Applicant, ScholarshipCriteria, AcademicScholarCriteria,
                    FinancialAssistanceCriteria, get_criteria, residency_matches)
from scoring import (validate_gwa, validate_income, validate_residency,
                     validate_application, validate_settings, validate_email,
                     validate_contact_number)


def make_applicant(gwa=1.5, income=100000, address="San Fernando, Pampanga"):
    return Applicant("Test Student", "test@example.com", "09171234567", address,
                     "BS IT", "2nd Year", gwa, income)


def make_criteria():
    return ScholarshipCriteria(max_gwa=2.0, max_income=250000, required_residency="Pampanga")


# ------------------------------------------------------------ eligibility
def test_qualified_applicant():
    eligible, reasons = make_criteria().check_eligibility(make_applicant())
    assert eligible is True
    assert reasons == []


def test_gwa_too_high_is_not_qualified():
    eligible, reasons = make_criteria().check_eligibility(make_applicant(gwa=2.5))
    assert eligible is False
    assert len(reasons) == 1 and "GWA" in reasons[0]


def test_income_too_high_is_not_qualified():
    eligible, reasons = make_criteria().check_eligibility(make_applicant(income=300000))
    assert eligible is False
    assert "income" in reasons[0]


def test_wrong_residency_is_not_qualified():
    eligible, reasons = make_criteria().check_eligibility(make_applicant(address="Cebu City"))
    assert eligible is False
    assert "Pampanga" in reasons[0]


def test_all_failed_requirements_are_explained():
    eligible, reasons = make_criteria().check_eligibility(
        make_applicant(gwa=3.0, income=900000, address="Cebu City"))
    assert eligible is False
    assert len(reasons) == 3


def test_exact_limits_still_qualify():
    eligible, _ = make_criteria().check_eligibility(make_applicant(gwa=2.0, income=250000))
    assert eligible is True


def test_blank_residency_rule_accepts_any_address():
    criteria = ScholarshipCriteria(required_residency="")
    eligible, _ = criteria.check_eligibility(make_applicant(address="Anywhere, Philippines"))
    assert eligible is True


def test_residency_matching_ignores_capital_letters():
    assert residency_matches("brgy 1, PAMPANGA", "pampanga") is True
    assert residency_matches("Cebu", "Pampanga") is False


# ------------------------------------------------- inheritance (child classes)
def test_academic_criteria_is_stricter_than_base():
    academic = AcademicScholarCriteria(max_gwa=2.0, max_income=250000)
    eligible, _ = academic.check_eligibility(make_applicant(gwa=1.9))
    assert isinstance(academic, ScholarshipCriteria)
    assert academic.effective_max_gwa() == 1.75
    assert eligible is False


def test_financial_criteria_is_stricter_than_base():
    financial = FinancialAssistanceCriteria(max_gwa=2.0, max_income=250000)
    eligible, _ = financial.check_eligibility(make_applicant(income=200000))
    assert financial.effective_max_income() == 150000
    assert eligible is False


def test_get_criteria_picks_the_right_class():
    base = {"max_gwa": 2.0, "max_income": 200000, "required_residency": "",
            "academic_weight": 60, "financial_weight": 40}
    assert type(get_criteria(dict(base, scholarship_type="academic"))) is AcademicScholarCriteria
    assert type(get_criteria(dict(base, scholarship_type="financial"))) is FinancialAssistanceCriteria
    assert type(get_criteria(dict(base, scholarship_type="standard"))) is ScholarshipCriteria


def test_criteria_to_dictionary():
    data = make_criteria().to_dict()
    assert data["max_gwa"] == 2.0 and data["required_residency"] == "Pampanga"


# ------------------------------------------------------------ GWA validation
@pytest.mark.parametrize("text, expected", [("1.0", 1.0), ("2.5", 2.5), ("5", 5.0), (" 1.756 ", 1.76)])
def test_valid_gwa(text, expected):
    assert validate_gwa(text) == expected


@pytest.mark.parametrize("text", ["", "abc", "0.9", "5.1", "-1", "nan", "inf"])
def test_invalid_gwa(text):
    with pytest.raises(ValueError):
        validate_gwa(text)


# ---------------------------------------------------------- income validation
@pytest.mark.parametrize("text, expected", [("0", 0.0), ("150000", 150000.0), ("1,250,000.50", 1250000.5)])
def test_valid_income(text, expected):
    assert validate_income(text) == expected


@pytest.mark.parametrize("text", ["", "-5", "lots", "999999999999"])
def test_invalid_income(text):
    with pytest.raises(ValueError):
        validate_income(text)


# ------------------------------------------------------- residency validation
def test_valid_residency():
    assert validate_residency("  Brgy. Dau, Mabalacat, Pampanga ") == "Brgy. Dau, Mabalacat, Pampanga"


@pytest.mark.parametrize("text", ["", "   ", "abc"])
def test_invalid_residency(text):
    with pytest.raises(ValueError):
        validate_residency(text)


# ------------------------------------------------------ other invalid input
def test_email_and_contact_validation():
    assert validate_email(" Student@Example.COM ") == "student@example.com"
    for bad in ["", "no-at-sign", "a@b", "two@@example.com", "spaces in@example.com"]:
        with pytest.raises(ValueError):
            validate_email(bad)
    with pytest.raises(ValueError):
        validate_contact_number("call me")
    with pytest.raises(ValueError):
        validate_contact_number("123")


def test_application_form_collects_every_error():
    clean, errors = validate_application({"gwa": "9", "annual_income": "-1"})
    assert "gwa" in errors and "annual_income" in errors
    assert "full_name" in errors and "year_level" in errors
    assert clean["gwa"] is None


def test_good_application_form_has_no_errors():
    form = {"full_name": "Ana Cruz", "email": "ana@example.com", "contact_number": "09171234567",
            "address": "Angeles, Pampanga", "course": "BS IT", "year_level": "2nd Year",
            "gwa": "1.75", "annual_income": "120000"}
    clean, errors = validate_application(form)
    assert errors == {}
    assert clean["gwa"] == 1.75 and clean["annual_income"] == 120000.0


def test_settings_weights_must_add_up_to_100():
    form = {"scholarship_type": "standard", "max_gwa": "2", "max_income": "250000",
            "required_residency": "", "academic_weight": "70", "financial_weight": "40"}
    _, errors = validate_settings(form)
    assert "academic_weight" in errors
    form["financial_weight"] = "30"
    _, errors = validate_settings(form)
    assert errors == {}


def test_strict_mobile_number_validation():
    import pytest
    from scoring import validate_contact_number

    assert validate_contact_number("09171234567") == "09171234567"

    invalid_numbers = [
        "0917123456",       # Too short
        "091712345678",     # Too long
        "08171234567",      # Invalid prefix
        "0917abc4567",      # Contains letters
        "0917-123-4567",    # Contains special characters
        "0917 123 4567",    # Contains spaces
        "+639171234567",    # International format
        "",                # Empty input
    ]

    for number in invalid_numbers:
        with pytest.raises(ValueError):
            validate_contact_number(number)


    @pytest.mark.parametrize("address, required, expected", [
    ("Nagsaing, Calasiao, Pangasinan", "Pangasinan", True),
    ("Lingayen, PANGASINAN", "pangasinan", True),
    ("Lingayen, Pangasinan, Philippines", "Pangasinan", True),
    ("Tarlac City, Tarlac", "Pangasinan", False),
    ("Not Pangasinan, Tarlac", "Pangasinan", False),
    ("Pangasinan Street, Manila", "Pangasinan", False),
    ("Lingayen, Not Pangasinan", "Pangasinan", False),
    ("Pangasinan", "Pangasinan", False),
    ("", "Pangasinan", False),
    ("Cebu City", "", True),
])
    def test_exact_province_matching(address, required, expected):
        assert residency_matches(address, required) is expected
