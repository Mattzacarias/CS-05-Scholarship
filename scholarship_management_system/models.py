"""
models.py - Classes (OOP) for the Scholarship Management System.

PYTHON CONCEPTS DEMONSTRATED IN THIS FILE
  * Object-Oriented Programming : Applicant and ScholarshipCriteria classes
  * Inheritance                 : AcademicScholarCriteria and FinancialAssistanceCriteria
                                  inherit from the base ScholarshipCriteria class
  * Dictionaries                : to_dict() / from_dict() store data as key-value pairs
  * Selection statements        : if / elif / else in check_eligibility() and get_criteria()
"""


def residency_matches(address, required_residency):
    """Match the required province against the last address component."""

    required = " ".join(
        (required_residency or "").split()
    ).casefold()

    # No residency restriction.
    if not required:
        return True

    # Normalize the address components.
    parts = [
        " ".join(part.split()).casefold()
        for part in (address or "").split(",")
    ]

    # Allow an optional country suffix.
    if parts and parts[-1] == "philippines":
        parts.pop()

    # Require at least a locality and province.
    if len(parts) < 2 or not all(parts):
        return False

    # Match the province exactly.
    return parts[-1] == required


class Applicant:
    """OOP: one scholarship applicant (the data of one application)."""

    def __init__(self, full_name, email, contact_number, address, course,
                 year_level, gwa, annual_income, applicant_id=None, status="Pending"):
        self.applicant_id = applicant_id
        self.full_name = full_name
        self.email = email
        self.contact_number = contact_number
        self._address = address  # _protected: intended for this class and subclasses
        self.course = course
        self.year_level = year_level
        self.gwa = float(gwa)
        self.__annual_income = float(annual_income)  # __private: name-mangled attribute
        self.status = status

    @property
    def address(self):
        return self._address

    @property
    def annual_income(self):
        return self.__annual_income

    def to_dict(self):
        """DICTIONARY: store the applicant's information as key-value pairs."""
        return {
            "id": self.applicant_id,
            "full_name": self.full_name,
            "email": self.email,
            "contact_number": self.contact_number,
            "address": self.address,
            "course": self.course,
            "year_level": self.year_level,
            "gwa": self.gwa,
            "annual_income": self.annual_income,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data):
        """Build an Applicant from a dictionary (for example, a database row)."""
        return cls(
            full_name=data.get("full_name", ""),
            email=data.get("email", ""),
            contact_number=data.get("contact_number", ""),
            address=data.get("address", ""),
            course=data.get("course", ""),
            year_level=data.get("year_level", ""),
            gwa=data.get("gwa", 5.0),
            annual_income=data.get("annual_income", 0),
            applicant_id=data.get("id"),
            status=data.get("status", "Pending"),
        )


class ScholarshipCriteria:
    """
    OOP + BASE CLASS: the scholarship requirements and score weights.

    GWA uses the Philippine scale: 1.0 is the BEST grade and 5.0 is failing,
    so a LOWER GWA is better.
    """

    type_key = "standard"
    type_label = "Standard Scholarship"
    type_description = "Uses exactly the limits set by the coordinator."

    def __init__(self, max_gwa=2.0, max_income=250000.0, required_residency="",
                 academic_weight=60.0, financial_weight=40.0):
        self.max_gwa = float(max_gwa)
        self.max_income = float(max_income)
        self.required_residency = required_residency
        self.academic_weight = float(academic_weight)
        self.financial_weight = float(financial_weight)

    # These two methods are OVERRIDDEN by the child classes below (inheritance).
    def effective_max_gwa(self):
        return self.max_gwa

    def effective_max_income(self):
        return self.max_income

    def check_eligibility(self, applicant):
        """
        SELECTION STATEMENTS: check each requirement with if statements.
        Returns (is_eligible, list_of_reasons_for_failing).
        """
        reasons = []

        if applicant.gwa > self.effective_max_gwa():
            reasons.append(
                "GWA of %.2f is above the maximum allowed GWA of %.2f."
                % (applicant.gwa, self.effective_max_gwa()))

        if applicant.annual_income > self.effective_max_income():
            reasons.append(
                "Annual family income of PHP %s is above the maximum of PHP %s."
                % (format(applicant.annual_income, ",.2f"),
                   format(self.effective_max_income(), ",.2f")))

        if not residency_matches(applicant.address, self.required_residency):
            reasons.append(
                "Address does not show the required residency: %s."
                % self.required_residency)

        if len(reasons) == 0:
            return True, reasons
        else:
            return False, reasons

    def to_dict(self):
        """DICTIONARY: the scholarship criteria stored as key-value pairs."""
        return {
            "scholarship_type": self.type_key,
            "max_gwa": self.effective_max_gwa(),
            "max_income": self.effective_max_income(),
            "required_residency": self.required_residency,
            "academic_weight": self.academic_weight,
            "financial_weight": self.financial_weight,
        }


class AcademicScholarCriteria(ScholarshipCriteria):
    """INHERITANCE: an honors-type scholarship with a stricter GWA limit."""

    type_key = "academic"
    type_label = "Academic Excellence Scholarship"
    type_description = "Stricter grades: the GWA limit can never be worse than 1.75."
    STRICTEST_GWA = 1.75

    def effective_max_gwa(self):
        # min() picks the smaller (stricter) of the two limits.
        return min(self.max_gwa, self.STRICTEST_GWA)


class FinancialAssistanceCriteria(ScholarshipCriteria):
    """INHERITANCE: a need-based scholarship with a stricter income limit."""

    type_key = "financial"
    type_label = "Financial Assistance Scholarship"
    type_description = "Stricter income: the income limit can never be above PHP 150,000."
    STRICTEST_INCOME = 150000.0

    def effective_max_income(self):
        return min(self.max_income, self.STRICTEST_INCOME)


# Dictionary used by the settings page to list the scholarship types.
CRITERIA_TYPES = {
    "standard": ScholarshipCriteria,
    "academic": AcademicScholarCriteria,
    "financial": FinancialAssistanceCriteria,
}


def get_criteria(settings):
    """SELECTION STATEMENTS: choose the right criteria class from saved settings."""
    kind = settings.get("scholarship_type", "standard")
    if kind == "academic":
        criteria_class = AcademicScholarCriteria
    elif kind == "financial":
        criteria_class = FinancialAssistanceCriteria
    else:
        criteria_class = ScholarshipCriteria

    return criteria_class(
        max_gwa=settings.get("max_gwa", 2.0),
        max_income=settings.get("max_income", 250000.0),
        required_residency=settings.get("required_residency", ""),
        academic_weight=settings.get("academic_weight", 60.0),
        financial_weight=settings.get("financial_weight", 40.0),
    )
