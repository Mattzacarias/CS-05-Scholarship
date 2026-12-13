
# DAYEW ISKO

### Every Potential Deserves Recognition.

DAYEW ISKO is a Python Flask-based Scholarship Application Screening and Ranking System designed to manage scholarship applications, automate eligibility screening, rank qualified applicants, support committee evaluations, record coordinator decisions, and maintain an audit trail.

| Project Information | Details |
|---|---|
| System Name | DAYEW ISKO |
| Case Study | CS-05 â€“ Scholarship Application Screening and Ranking |
| Course | ELEC4 |
| Application Type | Web-Based Information System |
| Backend | Python Flask |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript, Bootstrap and Jinja2 |
| External API | Philippine Standard Geographic Code (PSGC) |
| Deployment Platform | Render |
| Live URL | [Open the DAYEW ISKO](https://dayew-isko-cs05.onrender.com) |
| Automated Testing | 122/122 Pytest Tests Passed |

---

## Table of Contents

1. Problem, Objectives and Users
2. System Features
3. Technology Stack and Installed Modules
4. System Architecture
5. Processing Pipeline
6. Course Topics Map
7. RESTful API
8. External API Integration
9. Payments
10. Installation and Local Setup
11. Environment Variables
12. Database and Sample Data
13. Software Testing
14. Deployment
15. AI Slop vs. Engineered Comparison
16. AI Usage Disclosure
17. Contributors
18. Public Information Pages
19. Sample Login Accounts
20. Presentation Checklist

---

## 1. Problem, Objectives and Users

### Problem Statement

Scholarship applications contain academic, financial and residential information that must be evaluated accurately and consistently.

Traditional scholarship evaluation processes may involve repetitive manual checking, inconsistent screening criteria, difficulty comparing applicants, and limited monitoring of application progress.

DAYEW ISKO addresses these challenges by providing a centralized platform for scholarship application submission, automated eligibility screening, weighted ranking, committee evaluation, coordinator decisions and audit tracking.

### System Objectives

- Collect and validate scholarship applications.
- Apply configurable scholarship eligibility criteria.
- Calculate academic and financial weighted scores.
- Rank qualified scholarship applicants.
- Provide a shared application review queue for committee members.
- Support committee evaluations and recommendations.
- Allow scholarship coordinators to approve, reject or return applications for re-evaluation.
- Allow applicants to monitor their application progress.
- Maintain application records, review history and audit trails.
- Integrate Philippine geographic data to assist applicants in completing their residential addresses.

### System Users

The system has three primary user roles.

| Role | Responsibilities |
|---|---|
| Applicant | Registers an account, submits scholarship information and monitors application progress. |
| Committee Member | Claims applications from the shared review queue, evaluates applicants and submits recommendations. |
| Scholarship Coordinator | Manages scholarship criteria, reviews committee recommendations and issues final scholarship decisions. |

The scholarship coordinator retains final approval and rejection authority. Committee recommendations are not considered final scholarship decisions.

---

## 2. System Features

### 2.1 Applicant Features

- Account registration.
- Secure account login and logout.
- Applicant dashboard.
- Scholarship application submission.
- Upload of five required supporting documents:
  - Certificate of Registration (COR).
  - Certificate of Grades / Transcript of Records.
  - Certificate of Indigency.
  - Proof of Family Income.
  - Certificate of Residency.
- PDF, JPG, JPEG, and PNG uploads, with a 5 MB per-file limit.
- Private file storage outside the public `static` directory.
- Applicant visibility of per-document verification status and reviewer remarks.
- Replacement uploads for documents returned for correction.
- Required field validation.
- Academic and financial information validation.
- Province selection.
- City or municipality selection.
- Barangay selection.
- Automatic residential address generation.
- Manual address entry fallback.
- Automated eligibility screening results.
- Application progress tracker.
- Review cycle monitoring.
- Final application status and decision tracking.

### 2.2 Committee Member Features

- Committee member dashboard.
- Shared application review queue.
- Application claiming.
- Application releasing.
- Applicant information review.
- Eligibility information review.
- Academic and financial information evaluation.
- Secure download and individual verification of uploaded supporting documents.
- Per-document `Pending Review`, `Verified`, or `Needs Correction` status.
- Committee recommendations.
- Review history.
- Returned application re-evaluation.
- Conflict-of-interest declaration support.
- Submission of recommendations to the scholarship coordinator.

### 2.3 Scholarship Coordinator Features

- Scholarship screening overview.
- Dashboard summary cards.
- Application management.
- Application search and filtering.
- Paginated application records.
- Configurable scholarship eligibility criteria.
- Academic and financial weight configuration.
- Qualified applicant rankings.
- Committee recommendation review with supporting-document access.
- Final scholarship approval.
- Final scholarship rejection.
- Return applications to the shared committee queue.
- Review cycle history.
- Audit trail and decision history.
- Processing pipeline management.
- Scholarship settings management.

### 2.4 System-Wide Features

- Role-based authentication and authorization for private document downloads.
- File extension and file-signature validation for supporting documents.
- Password hashing.
- CSRF protection.
- Session security.
- Server-side validation.
- Parameterized database queries.
- Protected application operations.
- JSON REST API.
- Six-stage processing pipeline.
- Automated eligibility screening.
- Weighted applicant ranking.
- PSGC external API integration.
- HTTPS certificate verification.
- Location data caching.
- Friendly API error handling.
- Light and dark theme support.
- Consistent DAYEW ISKO branding.
- System architecture documentation.
- Before-and-after UI/UX comparison.
- Automated software testing.

### 2.5 Interface Screenshots

The following screenshots show the visual differences between the preserved pre-redesign system and the engineered DAYEW ISKO implementation.

#### Desktop Landing Page

| Before Redesign | After Redesign |
|---|---|
| ![Before Landing Page](../scholarship_management_system/static/images/comparison/before-home.png) | ![After Landing Page](../scholarship_management_system/static/images/comparison/after-home.png) |

#### Desktop Management Dashboard

| Before Redesign | After Redesign |
|---|---|
| ![Before Coordinator Dashboard](../scholarship_management_system/static/images/comparison/before-coordinator.png) | ![After Coordinator Dashboard](../scholarship_management_system/static/images/comparison/after-coordinator.png) |

#### Mobile Management Dashboard

| Before Redesign | After Redesign |
|---|---|
| ![Before Mobile Dashboard](../scholarship_management_system/static/images/comparison/before-mobile-coordinator.png) | ![After Mobile Dashboard](../scholarship_management_system/static/images/comparison/after-mobile-coordinator.png) |

The screenshots document the visual differences between the preserved pre-redesign system and the engineered DAYEW ISKO implementation.

The main interface redesign focuses on desktop usage. Mobile screenshots are included as comparison evidence and do not independently establish complete mobile optimization.
## 3. Technology Stack and Installed Modules

### 3.1 Technologies

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| Flask | Web application framework |
| SQLite | Relational database management |
| Jinja2 | Dynamic HTML template rendering |
| HTML5 | Web page structure |
| CSS3 | Interface styling and branding |
| Bootstrap 5.3 | Layout and interface components |
| Bootstrap Icons | Interface icons |
| JavaScript | Interactive interface functionality |
| Werkzeug | Password hashing and security utilities |
| urllib | External HTTP requests |
| ssl | HTTPS connection verification |
| certifi | Trusted HTTPS certificate bundle |
| python-dotenv | Environment variable configuration |
| pytest | Automated regression testing |
| unittest | Python unit and integration testing |
| Gunicorn | Production WSGI server |
| Git | Version control |
| GitHub | Repository hosting and collaboration |
| Render | Target deployment platform |

### 3.2 Python Packages

The required Python packages are listed in `requirements.txt`.

Install the project dependencies using:

```bash
python -m pip install -r requirements.txt
```

Display installed packages:

```bash
python -m pip list
```

Generate a complete package version record when required:

```bash
python -m pip freeze > requirements-lock.txt
```

The latest verified local automated testing was completed using Python 3.14.7.

The `requirements.txt` file remains the primary installation specification.

---

## 4. System Architecture

DAYEW ISKO uses a layered web application architecture consisting of presentation, application logic, database storage and external API integration.

The system serves three primary users: applicants, committee members and scholarship coordinators.

### 4.1 Architecture Diagram

```mermaid
flowchart TD

    A[Applicant] --> UI
    B[Committee Member] --> UI
    C[Scholarship Coordinator] --> UI

    UI[Web Interface] --> AUTH[Authentication and Role-Based Access]

    AUTH --> FLASK[Flask Backend and REST API]

    FLASK --> VAL[Application Validation]
    FLASK --> ELIG[Eligibility and Weighted Scoring]
    FLASK --> REV[Committee Evaluation]
    FLASK --> DEC[Coordinator Decisions]
    FLASK --> PIPE[Processing Pipeline]
    FLASK --> AUDIT[Audit Logging]
    FLASK --> PSGC[PSGC API Service]

    VAL --> DB[(SQLite Database)]
    ELIG --> DB
    REV --> DB
    DEC --> DB
    PIPE --> DB
    AUDIT --> DB

    PSGC --> EXT[External PSGC API]

    DB --> OUT[Dashboards, Rankings and Application History]

    OUT --> UI
```

### 4.2 Presentation Layer

The presentation layer provides the user interface through:

- HTML templates.
- CSS stylesheets.
- Bootstrap components.
- JavaScript functionality.
- Jinja2 template rendering.
- Role-specific dashboards.

### 4.3 Application Layer

The application layer handles:

- User authentication.
- Role-based authorization.
- Application validation.
- Scholarship eligibility screening.
- Weighted scoring and ranking.
- Committee evaluation.
- Coordinator decisions.
- Application status tracking.
- Processing pipeline execution.
- Audit logging.
- External API communication.

### 4.4 Database Layer

SQLite stores:

- User accounts.
- Scholarship applications.
- Scholarship settings.
- Committee reviews.
- Final decisions.
- Audit records.
- Activity records.
- Committee conflict declarations.
- Processing pipeline runs and results.

### 4.5 External API Layer

The system communicates with the PSGC API to retrieve Philippine administrative-area information.

The external service provides:

- Regions.
- Provinces.
- Cities.
- Municipalities.
- Barangays.

The browser communicates with internal Flask API endpoints instead of directly contacting the external provider.

### 4.6 Scholarship Application Workflow

```mermaid
flowchart TD

    START([Start]) --> REGISTER[Register or Log In]

    REGISTER --> FORM[Complete Scholarship Application]

    FORM --> VALIDATE{Valid Application?}

    VALIDATE -->|No| FORM

    VALIDATE -->|Yes| SCREEN[Automated Eligibility Screening]

    SCREEN --> QUEUE[Shared Committee Review Queue]

    QUEUE --> CLAIM[Committee Member Claims Application]

    CLAIM --> REVIEW[Evaluate Application]

    REVIEW --> REC[Submit Recommendation]

    REC --> COORD[Scholarship Coordinator Review]

    COORD --> DECISION{Final Decision}

    DECISION -->|Approve| APPROVED[Approved Application]

    DECISION -->|Reject| REJECTED[Rejected Application]

    DECISION -->|Return for Re-evaluation| RETURN[Create Another Review Cycle]

    RETURN --> QUEUE

    APPROVED --> TRACK[Applicant Views Final Status]

    REJECTED --> TRACK

    TRACK --> END([End])
```

### 4.7 Architecture Documentation

Detailed architecture documentation is available through:

- In-app architecture page: `/architecture`
- Standalone documentation: `docs/architecture.html`
- Processing pipeline documentation: `docs/pipeline.md`
- Presentation guide: `docs/PRESENTATION_GUIDE.md`

The standalone architecture document should be synchronized with the current system implementation before final submission.

---

## 5. Processing Pipeline

DAYEW ISKO uses a six-stage data processing pipeline for scholarship application screening and ranking.

### Pipeline Architecture

```mermaid
flowchart LR

    A[Acquire] --> B[Validate]

    B --> C[Clean]

    C --> D[Process]

    D --> E[Store]

    E --> F[Serve]
```

### Pipeline Stages

| Stage | Description |
|---|---|
| Acquire | Retrieves scholarship application records from the database. |
| Validate | Checks required fields, GWA values and annual income. |
| Clean | Normalizes application data, trims unnecessary spaces and removes duplicate email records from the processing batch. |
| Process | Evaluates eligibility, calculates weighted scores and ranks qualified applicants. |
| Store | Saves processing results, execution status, record counts and timing information. |
| Serve | Provides processed information to the dashboard, rankings and API. |

### Academic and Financial Scoring

The system supports configurable academic and financial weights.

Example scholarship criteria:

| Criteria | Example Value |
|---|---|
| Scholarship Type | Standard |
| Maximum GWA | 2.00 |
| Maximum Annual Family Income | PHP 250,000 |
| Required Residency | Pangasinan |
| Academic Weight | 60% |
| Financial Weight | 40% |

These values represent the configured demonstration criteria. The scholarship coordinator may update the settings when necessary.

The weighted ranking supports the scholarship evaluation process but does not automatically replace committee evaluation or the coordinator's final decision.

### Run the Processing Pipeline

```bash
python -m pipeline.run
```

The pipeline can also be executed through the authorized coordinator interface.

### Related Documentation

- `docs/pipeline.md`
- `pipeline/run.py`
- `pipeline/stages.py`
- `scoring.py`
- `models.py`

---

## 6. Course Topics Map

The system demonstrates the application of Python programming and software engineering concepts covered in ELEC4.

| ELEC4 Topic | System Implementation |
|---|---|
| Variables, data types, comments, input and arithmetic | `scoring.py`: academic, financial and total score calculations; `scripts/seed.py`: sample records |
| Strings and string methods | `scoring.py`: input validators; `pipeline/stages.py`: data cleaning |
| Selection and loops | `models.py`: eligibility checks; `scoring.py`: conditional calculations; `pipeline/stages.py`: record processing |
| Lists, tuples and dictionaries | Application records, scoring results, API JSON payloads and template configurations |
| Functions and modules | `pipeline/`, `services/`, `models.py`, `database.py` and `scoring.py` |
| Sets | Duplicate email detection in `CleanStage.run()` |
| Exceptions and file I/O | Database error handling, PSGC service errors and pipeline execution logging |
| Recursion | `pipeline/stages.py`: `flatten_errors()` |
| Object-oriented programming | Applicant, scholarship criteria and pipeline stage classes |
| Constructors | Initialization of applicant and scholarship criteria objects |
| Instance variables and methods | Applicant information, eligibility rules and scoring behavior |
| Access modifiers | Protected address and private annual income attributes in the Applicant class |
| Encapsulation | Read-only properties exposing applicant values |
| Inheritance | Academic and financial assistance scholarship criteria classes |
| Polymorphism | Overridden methods in scholarship criteria and pipeline stage subclasses |
| External API | PSGC administrative-area integration |
| RESTful API | JSON application and processing endpoints |
| Database integration | SQLite database operations |
| Unit testing | Python unittest test suite |
| Automated testing | Pytest regression and integration tests |
| Version control | Git branches, commits, pull requests and GitHub collaboration |

---

## 7. RESTful API

DAYEW ISKO provides JSON REST API endpoints for application management, geographic data retrieval and pipeline execution.

Protected operations require authentication and appropriate authorization.

### 7.1 Application API

| Method | Endpoint | Description | Access |
|---|---|---|---|
| GET | `/api/applications` | Retrieve own or authorized application records | Applicant / Coordinator |
| POST | `/api/applications` | Submit or update an applicant's application | Applicant |
| GET | `/api/applications/{id}` | Retrieve a specific application | Owner / Authorized Coordinator |
| PUT | `/api/applications/{id}` | Update an application | Coordinator |
| DELETE | `/api/applications/{id}` | Permanent deletion is restricted | Coordinator |

Permanent application deletion returns HTTP 409 to preserve application records and accountability.

### 7.2 PSGC API

| Method | Endpoint | Description | Access |
|---|---|---|---|
| GET | `/api/psgc/regions` | Retrieve Philippine regions | Public |
| GET | `/api/psgc/provinces` | Retrieve provinces and Metro Manila | Public |
| GET | `/api/psgc/provinces/{code}/cities` | Retrieve cities and municipalities | Public |
| GET | `/api/psgc/cities/{city_code}/barangays` | Retrieve barangays for a city or municipality | Public |

### 7.3 Processing Pipeline API

| Method | Endpoint | Description | Access |
|---|---|---|---|
| POST | `/api/pipeline/run` | Execute the scholarship screening pipeline | Authorized Coordinator |

### 7.4 CSRF Protection

State-changing requests require the appropriate CSRF token.

Retrieve a CSRF token from:

```http
GET /api/csrf-token
```

Include the token in the request header:

```http
X-CSRF-Token: <csrf-token>
```

The token must belong to the same authenticated cookie session.

Retrieve a fresh token after logging in.

See `SECURITY_UPDATE.md` for additional security configuration.

### 7.5 Example Application Request

```json
{
  "full_name": "Alex Santos",
  "email": "alex@example.test",
  "contact_number": "09171234567",
  "address": "Bolaoen, Bugallon, Pangasinan",
  "course": "BS Information Technology",
  "year_level": "2nd Year",
  "gwa": "1.50",
  "annual_income": "90000"
}
```

The example contains fictional applicant information.

### 7.6 HTTP Response Codes

| Status Code | Description |
|---|---|
| 200 | Successful request |
| 201 | Application successfully submitted |
| 400 | Invalid request or application validation error |
| 401 | Authentication required |
| 403 | Unauthorized operation |
| 404 | Requested resource not found |
| 409 | Restricted or conflicting operation |
| 500 | Internal server or processing error |
| 503 | External service temporarily unavailable |

### 7.7 Example Validation Error

```json
{
  "error": "Please correct the application fields.",
  "fields": {
    "full_name": "Full name is required."
  }
}
```

---

## 8. External API Integration

### Philippine Standard Geographic Code (PSGC)

The system integrates Philippine administrative-area information using the external PSGC API provider.

**API Base URL:**

https://psgc.cloud/api

**API Documentation:**

https://psgc.cloud/api-docs

### 8.1 Purpose

The integration assists applicants in completing their residential address by providing selectable administrative-area information.

The completed address is used during scholarship residency screening.

### 8.2 Address Selection Workflow

```mermaid
flowchart LR

    A[Select Province] --> B[Select City or Municipality]

    B --> C[Select Barangay]

    C --> D[Generate Complete Address]

    D --> E[Application Form]
```

Example completed address:

```text
Bolaoen, Bugallon, Pangasinan
```

Applicants may manually edit or enter their address when necessary.

### 8.3 Internal API Endpoints

```http
GET /api/psgc/regions

GET /api/psgc/provinces

GET /api/psgc/provinces/{code}/cities

GET /api/psgc/cities/{city_code}/barangays
```

### 8.4 Barangay API Integration

Barangay information is retrieved only for the selected city or municipality.

The backend uses the following external endpoint:

```text
v2/cities-municipalities/{city_code}/barangays
```

City and municipality codes must contain ten digits.

### 8.5 API Security and Reliability

- The browser communicates with internal Flask API routes.
- The backend communicates with the external PSGC API.
- External requests use Python's `urllib`.
- HTTPS certificate verification uses the `certifi` certificate bundle.
- Each external request has a 15-second timeout.
- Successful location results are cached in memory.
- Barangay records are cached separately for each city or municipality.
- Administrative-area names are normalized.
- Location records are sorted alphabetically.
- Incomplete provider records are filtered.
- Independent cities are mapped to their corresponding geographic provinces.
- Metro Manila is included as a separate selection.
- Invalid administrative-area codes are rejected.
- Friendly error messages are displayed when the provider is unavailable.
- Failed requests can be retried.
- Manual address entry remains available.

### 8.6 Barangay API Response Codes

| HTTP Status | Description |
|---|---|
| 200 | Barangay records successfully retrieved |
| 400 | Invalid city or municipality code |
| 503 | External barangay directory unavailable or no usable records returned |

### 8.7 Related Source Files

- `services/psgc.py`
- `app.py`
- `static/js/psgc-address.js`
- `templates/application_form.html`
- `tests/test_psgc_picker.py`

### 8.8 External API Testing

The PSGC automated test suite contains 29 passing tests, including 11 dedicated barangay tests.

External HTTP requests are mocked during automated testing, allowing the tests to run without depending on live external API availability.

Live provider availability is separate from automated testing success.

---

## 9. Payments

Not applicable.

DAYEW ISKO is a scholarship application screening and ranking system.

The system does not collect payments, charge application fees or perform financial transactions.

---

## 10. Installation and Local Setup

### 10.1 Prerequisites

- Python 3.11 or newer, using a version compatible with the project dependencies.
- Git.
- Visual Studio Code or another code editor.
- Web browser.
- Internet connection for live PSGC API retrieval.

### 10.2 Clone the Repository

```bash
git clone https://github.com/Mattzacarias/CS-05-Scholarship.git
```

Navigate to the project directory:

```bash
cd CS-05-Scholarship
cd scholarship_management_system
```

### 10.3 Create a Virtual Environment

```bash
python -m venv .venv
```

### 10.4 Activate the Virtual Environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Windows Command Prompt:

```bat
.venv\Scripts\activate.bat
```

### 10.5 Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 10.6 Configure the Environment

Review `.env.example` and `SECURITY_UPDATE.md`.

Create a local `.env` file when needed.

Example local configuration:

```env
APP_ENV=development
DATABASE_PATH=scholarship.db
AUTO_SEED=false
```

Configure a private `SECRET_KEY` for local development.

A random secret can be generated using:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Do not commit actual secret keys or private environment files.

### 10.7 Initialize Demonstration Data

For classroom demonstrations, use a separate demonstration database.

Windows PowerShell example:

```powershell
$env:DATABASE_PATH = Join-Path (Get-Location) "scholarship_demo.db"
python -m scripts.seed
```

Use this database only for sample data and local demonstrations.

### 10.8 Run Automated Tests

```bash
python -m pytest -q
```

Run the dedicated Python unittest suite:

```bash
python -m unittest tests.test_unittest_suite -v
```

### 10.9 Run the Processing Pipeline

```bash
python -m pipeline.run
```

### 10.10 Start the Flask Application

```bash
python app.py
```

Open the local application:

```text
http://127.0.0.1:8000
```

Stop the server using:

```text
Ctrl + C
```

---

## 11. Environment Variables

The system uses environment variables to manage application configuration.

| Variable | Purpose | Example |
|---|---|---|
| `SECRET_KEY` | Flask session signing secret | Private random value |
| `ADMIN_EMAIL` | Optional initial coordinator email | `admin@example.test` |
| `ADMIN_PASSWORD` | Optional initial coordinator password | Private password |
| `ADMIN_NAME` | Initial coordinator display name | `Scholarship Coordinator` |
| `DATABASE_PATH` | SQLite database location | `scholarship.db` |
| `UPLOAD_FOLDER` | Private supporting-document storage directory | `instance/private_uploads` |
| `APP_ENV` | Application environment | `development` or `production` |
| `AUTO_SEED` | Enables automatic demonstration data seeding | `false` or `true` |

### Security Reminders

- Do not commit `.env` files.
- Do not commit secret keys.
- Do not commit private credentials.
- Do not commit SQLite databases containing applicant records.
- Do not expose real applicant information in screenshots.
- Keep `UPLOAD_FOLDER` outside publicly served directories such as `static`.
- Give the upload directory restricted filesystem permissions and include it in backups.
- Use persistent storage for uploaded files in production; instance-local or ephemeral filesystems can lose documents after restarts or redeployments.
- Use secure production configuration when deploying publicly.
- Disable publicly known demonstration accounts before using the system with real applicants.
- Review `SECURITY_UPDATE.md` before production deployment.

---

## 12. Database and Sample Data

### 12.1 Database Management System

DAYEW ISKO uses SQLite to store scholarship application information and system records.

### 12.2 Database Tables

| Table | Purpose |
|---|---|
| `users` | Stores user accounts and assigned roles |
| `applications` | Stores scholarship application information |
| `application_documents` | Stores private file metadata, document verification status, reviewer, and remarks |
| `scholarship_settings` | Stores configurable scholarship eligibility criteria |
| `committee_reviews` | Stores committee evaluations and recommendations |
| `final_decisions` | Stores final coordinator decisions |
| `audit_logs` | Stores application decision and audit history |
| `activity_logs` | Stores system activities |
| `committee_conflicts` | Stores committee conflict declarations |
| `pipeline_results` | Stores processed application results |
| `pipeline_runs` | Stores pipeline execution information |

### 12.3 User Roles

| Database Role | System Role |
|---|---|
| `applicant` | Applicant |
| `committee` | Committee Member |
| `admin` | Scholarship Coordinator |

The `admin` role represents the coordinator's administrative privileges in the existing implementation.

### 12.4 Demonstration Data

The system includes a seeding script for generating fictional classroom demonstration records.

Run:

```bash
python -m scripts.seed
```

The existing documented seed configuration includes:

| Role or Table | Documented Seed Records |
|---|---:|
| Applicant users | 20 |
| Committee member users | 20 |
| Coordinator users | 20 |
| Scholarship applications | 20 |
| Committee reviews | 23 |
| Final coordinator decisions | 20 |
| Audit trail entries | 20 |
| Activity log entries | 84 |
| Committee conflict declarations | 20 |
| Processed pipeline results | 20 |
| Pipeline run logs | 20 |

These counts describe the previously documented seed configuration. Actual database counts must be verified after running the current seed script and may change as users interact with the system.

### 12.5 Review History

The demonstration data includes application decisions and review history to support the presentation of:

- Approved applications.
- Rejected applications.
- Returned applications.
- Committee review queues.
- Coordinator review queues.
- Re-evaluation cycles.
- Audit and activity records.

### 12.6 Demonstration Accounts

All seeded records are intended for classroom demonstration.

Passwords are stored as hashes.

Do not use demonstration credentials for real scholarship operations.

### 12.7 Automatic Seeding

When enabled through `AUTO_SEED=true`, the application supports automatic demonstration data creation through its startup process.

This feature is intended for demonstration deployments where the database may not persist between application restarts.

Automatic demonstration seeding should be disabled for production environments containing real applicant information.

---

## 13. Software Testing

DAYEW ISKO uses pytest and Python unittest to verify application functionality, validation, security behavior, processing pipeline execution and external API integration.

### 13.1 Latest Verified Local Testing Results

| Test Suite | Passed | Failed | Execution Time |
|---|---:|---:|---:|
| Complete Pytest Suite | 122 | 0 | 92.76 seconds |
| Python Unittest Suite | 15 | 0 | 3.976 seconds |
| PSGC Integration Tests | 29 | 0 | 1.87 seconds |
| Barangay-Specific Tests | 11 | 0 | 1.38 seconds |

**Complete automated regression test result: 122/122 passed.**

**Passing rate: 100%.**

The Python unittest and PSGC tests are included in the complete pytest suite and must not be counted again as additional unique tests.

The missing-full-name comparative check was also executed separately for both versions.

### 13.2 Test Files

| File | Purpose |
|---|---|
| `tests/test_app.py` | Application routes and system functionality |
| `tests/test_eligibility.py` | Eligibility rules and input validation |
| `tests/test_scoring.py` | Academic and financial score calculations |
| `tests/test_security.py` | Authentication, authorization and security |
| `tests/test_psgc_picker.py` | PSGC location integration |
| `tests/test_seed.py` | Demonstration data seeding |
| `tests/test_unittest_suite.py` | REST API, pipeline and service testing |
| `tests/csrf_helpers.py` | CSRF-aware automated request utilities |
| `tests/conftest.py` | Shared pytest configuration |

### 13.3 Run Complete Regression Testing

```bash
python -m pytest -q
```

Latest verified output:

```text
122 passed in 92.76s (0:01:32)
```

### 13.4 Run Python Unittest

```bash
python -m unittest tests.test_unittest_suite -v
```

Latest verified output:

```text
Ran 15 tests in 3.976s

OK
```

### 13.5 Run PSGC Integration Tests

```bash
python -m pytest tests/test_psgc_picker.py -v
```

Latest verified output:

```text
29 passed in 1.87s
```

### 13.6 Run Barangay-Specific Tests

```bash
python -m pytest tests/test_psgc_picker.py -k barangay -v
```

Latest verified output:

```text
11 passed, 18 deselected in 1.38s
```

### 13.7 Barangay API Test Coverage

| Test Scenario | Result |
|---|---|
| Barangay name normalization and sorting | Passed |
| Barangay response caching | Passed |
| Separate cache for each city or municipality | Passed |
| Incomplete provider record filtering | Passed |
| Invalid city or municipality code rejection | Passed |
| Empty provider response handling | Passed |
| External provider failure handling | Passed |
| Successful API response with HTTP 200 | Passed |
| Invalid API request with HTTP 400 | Passed |
| Empty results response with HTTP 503 | Passed |
| Provider unavailable response with HTTP 503 | Passed |

All 11 dedicated barangay tests passed.

### 13.8 Comparative Unit Testing

The selected comparative feature is scholarship application validation.

| Test Scenario | Expected Behavior | Before | After |
|---|---|---|---|
| Positive Test | Accept a valid application with HTTP 201 | Passed | Passed |
| Negative Test | Reject a missing full name with HTTP 400 | Passed | Passed |
| Invalid Input Test | Reject GWA of 9.00 with HTTP 400 | Passed | Passed |
| Pipeline Boundary Test | Accept GWA of 1.00 and reject GWA of 5.10 | Passed | Passed |

Both versions passed all four comparative scenarios.

### 13.9 Automated Test Suite Comparison

| Measurement | Before Engineering | After Engineering |
|---|---:|---:|
| Total Pytest Tests | 78 | 122 |
| Passed Pytest Tests | 78 | 122 |
| Failed Pytest Tests | 0 | 0 |
| Pytest Passing Rate | 100% | 100% |
| Python Unittest Tests Passed | 15 | 15 |
| Comparative Scenarios Passed | 4/4 | 4/4 |
| Pytest Execution Time | 11.17 seconds | 109.45 seconds |
| Unittest Execution Time | 2.874 seconds | 3.976 seconds |

### Automated Test Suite Expansion

```text
Original automated test count: 78

Engineered automated test count: 122

Net increase: 44 tests

Percentage increase: 56.41%
```

The automated test suite increased by 44 tests, representing a 56.41% increase in test count.

Both versions passed their respective test suites.

Execution durations are reported for documentation purposes and are not directly comparable because the test suites differ in size and scope.

### 13.10 Test Evidence

Existing documentation locations:

- `docs/pytest-results.txt`
- `docs/test-results.txt`
- `docs/seed-verification.txt`
- `screenshots/`

Generate updated test logs using PowerShell:

```powershell
python -m pytest -q 2>&1 |
    Tee-Object -FilePath docs/pytest-results.txt
```

```powershell
python -m unittest tests.test_unittest_suite -v 2>&1 |
    Tee-Object -FilePath docs/test-results.txt
```

Automated test success does not independently establish complete security, accessibility, production reliability or external API availability.

---

## 14. Deployment

### 14.1 Deployment Platform

The target deployment platform is Render.

The project uses:

- GitHub repository hosting.
- Render web service.
- Gunicorn production server.
- Environment variable configuration.
- SQLite database storage.

### 14.2 Deployment Configuration

Review the existing `render.yaml` configuration before deployment.

The expected application root directory is:

```text
scholarship_management_system
```

Expected build command:

```bash
pip install -r requirements.txt
```

Expected production start command:

```bash
gunicorn app:app --workers 1 --timeout 120
```

Using one worker helps avoid concurrent demonstration database initialization.

### 14.3 Deployment Procedure

1. Review and complete the final system changes.
2. Run the complete automated test suite.
3. Commit the reviewed project changes.
4. Push the feature branch to GitHub.
5. Complete the required group review and merge process.
6. Create or configure the Render web service.
7. Connect the appropriate GitHub repository and branch.
8. Configure the application root directory.
9. Configure the build and start commands.
10. Set the required environment variables.
11. Deploy the application.
12. Review the deployment logs.
13. Open and verify the generated public URL.
14. Test all three system roles.
15. Test application submission and evaluation.
16. Test the PSGC integration.
17. Test the processing pipeline.
18. Confirm the architecture and comparison pages load correctly.

### 14.4 Production Environment

Example environment configuration:

```env
APP_ENV=production
```

Set `SECRET_KEY` privately using a strong random value.

Set `UPLOAD_FOLDER` to a private directory on persistent storage when deploying with real applicant documents. The local default is `instance/private_uploads`. Do not point this setting to `static` or another publicly served folder. Configure `ADMIN_EMAIL`, `ADMIN_NAME` and `ADMIN_PASSWORD` only when needed.

Use `AUTO_SEED=true` only for an authorized demonstration deployment.

### 14.5 Deployment Limitations

Free hosting environments may have restrictions involving:

- Application inactivity.
- Instance restarts.
- Database persistence.
- External network requests.
- Available computing resources.

If the hosting service does not provide persistent storage, SQLite records and uploaded supporting documents may be lost when the application restarts or redeploys. Set `UPLOAD_FOLDER` to a persistent mounted directory or connect a private object-storage service before accepting real applicant files. A real scholarship deployment requires an appropriate persistent database, secure file storage, backups and additional operational security verification.

Confirm the hosting provider's current service limits before deployment.

### 14.6 Deployment Status

Production deployment has been verified. The DAYEW ISKO application is accessible through its deployed Render URL.

**Live URL:** [Open the DAYEW ISKO](https://dayew-isko-cs05.onrender.com)

The deployed application was accessed and tested to confirm that it is functioning as expected.

---

## 15. AI Slop vs. Engineered Comparison

The `/compare` page documents the visual and software engineering differences between the preserved pre-redesign system and the current DAYEW ISKO implementation.

### 15.1 Comparison Baseline

| Item | Details |
|---|---|
| Before Version | Preserved pre-redesign Git worktree |
| Before Commit | `9121d95` |
| Backup Branch | `backup/ui-before-redesign` |
| After Version | Current engineered DAYEW ISKO implementation |
| Selected Feature | Scholarship application validation |

The pre-redesign snapshot has not been independently verified as the actual first unreviewed AI-generated draft.

Therefore, the verified comparative testing is described as a pre-redesign versus engineered implementation comparison.

### 15.2 User Interface Comparison

The comparison includes:

- Desktop landing page.
- Desktop management dashboard.
- Mobile management dashboard.

Six screenshots are stored in:

```text
static/images/comparison/
```

Screenshot files:

```text
before-home.png
after-home.png

before-coordinator.png
after-coordinator.png

before-mobile-coordinator.png
after-mobile-coordinator.png
```

### 15.3 Verified Engineering Comparison

| Comparison Area | Pre-redesign Version | Engineered Version |
|---|---|---|
| User Interface | Earlier interface and dashboard layout | Consistent DAYEW ISKO branding and redesigned dashboards |
| Visual Hierarchy | Earlier presentation of navigation and content | Organized navigation, summary cards and information hierarchy |
| Application Validation | Passed four comparative scenarios | Passed four comparative scenarios |
| Application Record Protection | Administrative deletion permitted with HTTP 204 | Permanent deletion restricted with HTTP 409 |
| Security Testing | CSRF disabled in unittest configuration | CSRF-aware request testing |
| Automated Testing | 78 pytest tests passed | 122 pytest tests passed |
| Python Unittest | 15 tests passed | 15 tests passed |
| Test Database | Temporary testing database | Isolated temporary database per unittest |
| Comparison Evidence | Preserved source snapshot and screenshots | Updated interface, automated testing and engineering documentation |

Unverified characteristics of the original version are not presented as confirmed defects.

### 15.4 Engineered Features

The current implementation includes:

- Role-based dashboards.
- Shared committee review queue.
- Application claiming and releasing.
- Committee evaluations and recommendations.
- Coordinator final decisions.
- Return and re-evaluation cycles.
- Application progress tracking.
- Cascading PSGC address selection.
- Barangay API integration.
- HTTPS certificate verification.
- Location caching and retry functionality.
- Application search, filtering and pagination.
- Scholarship rankings.
- Audit trail presentation.
- Light and dark theme support.
- Automated test suite expansion.

### 15.5 Comparative Testing Results

| Test Scenario | Before | After |
|---|---|---|
| Positive Test | Passed | Passed |
| Negative Test | Passed | Passed |
| Invalid Input Test | Passed | Passed |
| Pipeline Boundary Test | Passed | Passed |

Both versions passed all four comparative scenarios.

The engineered system contains 44 more automated pytest tests than the preserved baseline.

### 15.6 Evidence Limitations

The comparison uses actual screenshots and recorded test execution results.

The available evidence does not independently establish:

- Complete accessibility compliance.
- Complete mobile responsiveness.
- Superior execution performance.
- Complete production security.
- The authenticity of the pre-redesign snapshot as the first unreviewed AI-generated draft.

The actual first unreviewed AI-generated implementation must be preserved separately if available.

Unreviewed AI-generated implementations must not be deployed publicly.

---

## 16. AI Usage Disclosure

AI-assisted development must be disclosed according to the course requirements.

The final group disclosure should identify:

- The AI tools used.
- The parts of the system generated with AI assistance.
- The source code reviewed and modified by group members.
- The interface designs developed with AI assistance.
- The debugging and testing assistance received.
- The documentation developed with AI assistance.
- The features manually implemented or verified by each group member.

The group must complete this disclosure using its actual development history.

AI-generated suggestions should be reviewed, tested and understood before being incorporated into the system.

Every group member must be able to explain their assigned implementation and contributions during the project defense without relying on AI assistance.

The group remains responsible for the accuracy, functionality, security and originality of the submitted system.

---


## 17. Contributors

DAYEW ISKO was collaboratively developed by three group members as part of the ELEC4 CS-05 case study.

| Contributor | GitHub Username | Contributions |
|---|---|---|
| Member 1 | `Mattzacarias` | Project setup, scholarship reference data, demonstration data seeding, PSGC province and city address picker, coordinator review queue integration, and deployment and testing documentation. |
| Member 2 | `henestydeguzman-arch` | DAYEW ISKO UI/UX redesign, branding, role-based dashboards, PSGC integration improvements, comparative testing, performance benchmarking, and engineering documentation. |
| Member 3 | `cyvenjohn` | Role-based scholarship workflow, audit logging, security hardening, system architecture documentation, and Render deployment and pipeline storage documentation. |

### Collaboration Practices

The group used Git and GitHub to manage source code, coordinate development, and track individual contributions.

- Developed features through separate branches.
- Used commits to document individual development activities.
- Integrated reviewed changes through pull requests.
- Resolved merge conflicts during collaboration.
- Tested integrated features before finalizing changes.
- Maintained technical and deployment documentation.

The listed contributions are based on the available Git commit history. Each member should be prepared to explain their assigned work and demonstrate the features they implemented during the project presentation.


## 18. Public Information Pages

The system includes public information pages for users and project presentation.

| Page | Route | Description |
|---|---|---|
| Home | `/` | Public landing page |
| How It Works | `/how-it-works` | Explains applicant, committee member and coordinator workflows |
| System Architecture | `/architecture` | Displays the system architecture and technical components |
| AI Slop Comparison | `/compare` | Displays before-and-after screenshots and engineering comparison |
| Login | `/login` | User account authentication |
| Registration | `/register` | Applicant account registration |

---

## 19. Sample Login Accounts

The system supports fictional demonstration accounts generated by the seed script.

Run:

```bash
python -m scripts.seed
```

### Classroom Demonstration Accounts

| Role | Email |
|---|---|
| Applicant | `demo.applicant01@example.test` |
| Committee Member | `demo.committee01@example.test` |
| Scholarship Coordinator | `demo.admin01@example.test` |

Classroom demonstration password:

```text
DemoPass123!
```

Additional demonstration accounts use the following ranges:

```text
demo.applicant01@example.test
to
demo.applicant20@example.test
```

```text
demo.committee01@example.test
to
demo.committee20@example.test
```

```text
demo.admin01@example.test
to
demo.admin20@example.test
```

The login page provides sample account shortcuts for demonstration purposes.

These credentials are intended only for authorized classroom demonstrations.

Disable or change seeded demonstration accounts before exposing a real production system to the public.

Never reuse the demonstration password for personal or production accounts.

---

## 20. Presentation Checklist

### Application Demonstration

- [ ] Show the DAYEW ISKO landing page.
- [ ] Present the system branding.
- [ ] Explain the three primary user roles.
- [ ] Register a new applicant account.
- [ ] Log in as the applicant.
- [ ] Open the scholarship application form.
- [ ] Demonstrate province selection.
- [ ] Demonstrate city or municipality selection.
- [ ] Demonstrate barangay selection.
- [ ] Show automatic address generation.
- [ ] Demonstrate invalid input validation.
- [ ] Submit a valid scholarship application.
- [ ] Show the eligibility screening result.
- [ ] Show the applicant progress tracker.

### Committee Evaluation

- [ ] Log in as a committee member.
- [ ] Open the shared application review queue.
- [ ] Claim an application.
- [ ] Review the applicant's information.
- [ ] Demonstrate application releasing when appropriate.
- [ ] Complete a committee evaluation.
- [ ] Submit a recommendation.

### Coordinator Decisions

- [ ] Log in as the scholarship coordinator.
- [ ] Show the screening overview.
- [ ] Open application management.
- [ ] Demonstrate search, filtering and pagination.
- [ ] Show scholarship settings.
- [ ] Explain academic and financial scoring weights.
- [ ] Show qualified applicant rankings.
- [ ] Review a committee recommendation.
- [ ] Demonstrate approval or rejection.
- [ ] Demonstrate returning an application for re-evaluation.
- [ ] Show the review cycle history.
- [ ] Show the audit trail.
- [ ] Explain protected application deletion.

### Technical Presentation

- [ ] Show the system architecture page.
- [ ] Explain the database structure.
- [ ] Explain the external PSGC integration.
- [ ] Execute the six-stage processing pipeline.
- [ ] Explain REST API endpoints.
- [ ] Explain authentication and authorization.
- [ ] Explain CSRF protection.
- [ ] Display installed Python packages.
- [ ] Run the complete automated test suite.
- [ ] Run the dedicated Python unittest suite.
- [ ] Present the PSGC testing results.
- [ ] Present the barangay-specific testing results.

### Engineering Comparison

- [ ] Show the before-and-after landing page screenshots.
- [ ] Show the before-and-after dashboard screenshots.
- [ ] Show the mobile dashboard comparison.
- [ ] Explain the comparative testing baseline.
- [ ] Present the four comparative validation scenarios.
- [ ] Explain the automated test suite expansion.
- [ ] Explain application record protection improvements.
- [ ] Discuss evidence limitations.

### Deployment and Documentation

- [ ] Verify the public deployment URL.
- [ ] Verify the production environment configuration.
- [ ] Verify all three roles on the deployed system.
- [ ] Verify external API functionality on the deployed system.
- [ ] Update the final test execution logs.
- [ ] Synchronize the standalone architecture documentation.
- [ ] Complete the AI usage disclosure.
- [ ] Complete the contributor information.
- [ ] Show the GitHub repository.
- [ ] Show individual member commits and contributions.
- [ ] Complete the final project review.

---

## Project Structure

```text
scholarship_management_system/
â”‚
â”œâ”€â”€ ai-slop/
â”‚   â””â”€â”€ README.md
â”‚
â”œâ”€â”€ docs/
â”‚   â”œâ”€â”€ architecture.html
â”‚   â”œâ”€â”€ pipeline.md
â”‚   â”œâ”€â”€ PRESENTATION_GUIDE.md
â”‚   â”œâ”€â”€ pytest-results.txt
â”‚   â”œâ”€â”€ seed-verification.txt
â”‚   â”œâ”€â”€ test-results.txt
â”‚   â””â”€â”€ UI_DESIGN_NOTES.md
â”‚
â”œâ”€â”€ pipeline/
â”‚   â”œâ”€â”€ run.py
â”‚   â””â”€â”€ stages.py
â”‚
â”œâ”€â”€ screenshots/
â”‚
â”œâ”€â”€ scripts/
â”‚   â””â”€â”€ seed.py
â”‚
â”œâ”€â”€ services/
â”‚   â””â”€â”€ psgc.py
â”‚
â”œâ”€â”€ static/
â”‚   â”œâ”€â”€ css/
â”‚   â”‚   â””â”€â”€ style.css
â”‚   â”œâ”€â”€ images/
â”‚   â”‚   â””â”€â”€ comparison/
â”‚   â”‚       â”œâ”€â”€ before-home.png
â”‚   â”‚       â”œâ”€â”€ after-home.png
â”‚   â”‚       â”œâ”€â”€ before-coordinator.png
â”‚   â”‚       â”œâ”€â”€ after-coordinator.png
â”‚   â”‚       â”œâ”€â”€ before-mobile-coordinator.png
â”‚   â”‚       â””â”€â”€ after-mobile-coordinator.png
â”‚   â””â”€â”€ js/
â”‚       â””â”€â”€ psgc-address.js
â”‚
â”œâ”€â”€ templates/
â”‚   â”œâ”€â”€ admin_applications.html
â”‚   â”œâ”€â”€ admin_base.html
â”‚   â”œâ”€â”€ admin_dashboard.html
â”‚   â”œâ”€â”€ admin_settings.html
â”‚   â”œâ”€â”€ applicant_dashboard.html
â”‚   â”œâ”€â”€ application_detail.html
â”‚   â”œâ”€â”€ application_form.html
â”‚   â”œâ”€â”€ architecture.html
â”‚   â”œâ”€â”€ audit_trail.html
â”‚   â”œâ”€â”€ base.html
â”‚   â”œâ”€â”€ compare.html
â”‚   â”œâ”€â”€ how_it_works.html
â”‚   â”œâ”€â”€ index.html
â”‚   â”œâ”€â”€ login.html
â”‚   â”œâ”€â”€ pipeline.html
â”‚   â”œâ”€â”€ rankings.html
â”‚   â””â”€â”€ register.html
â”‚
â”œâ”€â”€ tests/
â”‚   â”œâ”€â”€ conftest.py
â”‚   â”œâ”€â”€ csrf_helpers.py
â”‚   â”œâ”€â”€ test_app.py
â”‚   â”œâ”€â”€ test_eligibility.py
â”‚   â”œâ”€â”€ test_psgc_picker.py
â”‚   â”œâ”€â”€ test_scoring.py
â”‚   â”œâ”€â”€ test_security.py
â”‚   â”œâ”€â”€ test_seed.py
â”‚   â””â”€â”€ test_unittest_suite.py
â”‚
â”œâ”€â”€ app.py
â”œâ”€â”€ app_context.py
â”œâ”€â”€ database.py
â”œâ”€â”€ models.py
â”œâ”€â”€ scoring.py
â”œâ”€â”€ setup.py
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ pytest.ini
â”œâ”€â”€ render.yaml
â”œâ”€â”€ SECURITY_UPDATE.md
â”œâ”€â”€ .env.example
â”œâ”€â”€ .gitignore
â””â”€â”€ README.md
```

The directory structure highlights the main application files and is not intended as an exhaustive list of every repository file.

---

## Project Verification Status

| Verification Area | Status |
|---|---|
| UI/UX Redesign | Implemented |
| DAYEW ISKO Branding | Implemented |
| Applicant Workflow | Manually Demonstrated |
| Committee Workflow | Manually Demonstrated |
| Coordinator Workflow | Manually Demonstrated |
| Application Progress Tracking | Implemented |
| PSGC Province and Municipality Integration | Verified |
| PSGC Barangay Integration | Verified |
| Processing Pipeline | Manually Demonstrated |
| In-App System Architecture | Implemented |
| Before-and-After UI Comparison | Available |
| Comparative Validation Testing | 4/4 Passed in Both Versions |
| PSGC Integration Testing | 29/29 Passed |
| Barangay API Testing | 11/11 Passed |
| Python Unittest | 15/15 Passed |
| Latest Complete Pytest Regression Testing | 122/122 Passed |
| First Unreviewed AI Draft Verification | Pending |
| Equivalent Performance Comparison | Pending |
| Standalone Architecture Synchronization | Pending |
| Production Deployment Verification | Verified |
| Final Contributor Documentation | Pending |

---

## About DAYEW ISKO

DAYEW ISKO provides a structured approach to scholarship application screening and ranking through automated validation, configurable eligibility rules, weighted scoring, committee evaluation and coordinator decision-making.

The system aims to support consistent scholarship evaluation, organized application management and transparent review processes.

Developed for academic demonstration as part of the ELEC4 CS-05 case study.

**DAYEW ISKO â€” Every Potential Deserves Recognition.**
