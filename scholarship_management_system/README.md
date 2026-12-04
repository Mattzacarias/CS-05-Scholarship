# DAYEWISKO

**Every Potential Deserves Recognition.**

A Python Flask system for scholarship application submission, eligibility screening, weighted ranking, coordinator decisions and audit tracking.

**Live URL:** Add the deployed URL after hosting. **Case study:** CS-05 – Scholarship Application Screening and Ranking.

## 1. Problem, objectives and users

Scholarship applications contain academic, financial and residency details that must be checked consistently. This system gives applicants one place to submit their details and gives scholarship administrators tools to review eligibility, compare qualified applicants and record decisions.

**Objectives:** collect applications; validate required details; apply configurable scholarship rules; calculate academic and financial scores; rank qualified applicants; record committee decisions; and retain an audit trail.

**Users:** applicant and administrator/coordinator.

## 2. Features

- Applicant registration and login with hashed passwords.
- Scholarship application form with server-side validation.
- Configurable scholarship type, GWA limit, income limit, residency and score weights.
- Standard, academic and financial-assistance criteria classes.
- Eligibility reasons, weighted score and qualified-applicant ranking.
- Administrator review, approval/rejection/for-review decision and audit history.
- JSON REST API for application CRUD.
- PSGC regions API integration for Philippine administrative-area data.
- Processing pipeline page, architecture page and UI/UX comparison page.
- Responsive scholarship-office interface with high-contrast navigation, compact dashboard metrics, clear application statuses, and simplified applicant login and registration pages.

Add screenshots in `screenshots/` and embed them here before final submission.

## 3. Tech stack and installed modules

- Python 3.11 or newer; Flask 3.x; SQLite; Jinja templates; Bootstrap 5.3.
- Requests for the PSGC integration; Gunicorn for production serving.
- Installed direct modules: Flask, python-dotenv, pytest and Gunicorn. Flask also installs its required dependencies such as Werkzeug, Jinja2 and Click.
- Tests: Python built-in `unittest`; legacy pytest tests are retained.
- Hosting target: Render free web service (confirm current limits before deployment).

Install exact current versions, then run `pip freeze > requirements-lock.txt` if your instructor asks for a frozen package list. `requirements.txt` is the install specification.

## 4. System architecture

See [`docs/architecture.html`](docs/architecture.html) and the in-app `/architecture` page.

```mermaid
flowchart TD
 U[Applicants and administrators] --> UI[Flask pages]
 UI --> AUTH[Authentication and role checks]
 AUTH --> API[Python backend and REST API]
 API --> PIPE[Acquire, Validate, Clean, Process, Store, Serve]
 PIPE --> DB[(SQLite)]
 API --> PSGC[PSGC API]
 DB --> DASH[Dashboard, rankings and audit trail]
```

## 5. Processing pipeline

See [`docs/pipeline.md`](docs/pipeline.md), the admin-only `/pipeline` page and [`docs/PRESENTATION_GUIDE.md`](docs/PRESENTATION_GUIDE.md). Run it using `python -m pipeline.run`.

1. Acquire – reads scholarship application records.
2. Validate – checks required fields, GWA and annual income.
3. Clean – trims names, normalizes emails and removes duplicate email records from the processing batch.
4. Process – evaluates eligibility and ranks qualified applicants using the current scholarship criteria.
5. Store – saves pipeline run status, counts and timing to `pipeline_runs`.
6. Serve – exposes the results to the dashboard and API.

## 6. Course topics map

| ELEC4 topic | Where it is used |
|---|---|
| Variables, data types, comments, input and arithmetic | `scoring.py`: `calculate_academic_score`, `calculate_financial_score`, `calculate_total_score`; `scripts/seed.py` sample records |
| Strings and string methods | `scoring.py`: `validate_full_name`, `validate_email`; `pipeline/stages.py`: `CleanStage.run` |
| Selection and loops | `models.py`: `ScholarshipCriteria.check_eligibility`, `get_criteria`; `scoring.py`; `pipeline/stages.py` loops and checks |
| Lists, tuples and dictionaries | `scoring.py` result lists; `models.py` `to_dict`; API JSON payloads in `app.py` |
| Functions and modules | `pipeline/`, `services/`, `models.py`, `database.py`, `scoring.py` |
| Sets | `pipeline/stages.py`: `CleanStage.run` uses a set for duplicate-email detection |
| Exceptions and file I/O | `database.py`: `DatabaseError` and try/except/else/finally; `scoring.py`: validators; `services/psgc.py`: `PSGCServiceError`; `pipeline/run.py` logs run results |
| Recursion | `pipeline/stages.py`: `flatten_errors` recursively flattens nested validation errors |
| OOP, constructors, instance variables and methods | `models.py`: `Applicant`, `ScholarshipCriteria`; `pipeline/stages.py`: stage classes |
| Access modifiers | `models.py`: `Applicant._address` is protected and `Applicant.__annual_income` is private; read-only properties expose the values safely |
| Inheritance and polymorphism | `AcademicScholarCriteria` and `FinancialAssistanceCriteria` override methods in `models.py`; pipeline stage subclasses override `run()` |
| Git and GitHub | Group repository, branches, pull requests and individual member commits |

## 7. RESTful API

API endpoints return JSON. Permanent deletion is disabled (409 for coordinators). Errors use `{"error":"..."}`; validation errors may also include `fields`.

| Method | Path | Description | Request body | Response | Role |
|---|---|---|---|---|---|
| GET | `/api/applications` | List own applications or all applications | None | `{"data":[],"count":0}` | Applicant / Admin |
| POST | `/api/applications` | Submit or update own application | Application JSON fields | 201 with `id` and `data` | Applicant |
| GET | `/api/applications/{id}` | View one application | None | `{"data":{...}}` | Owner / Admin |
| PUT | `/api/applications/{id}` | Update an application | Application JSON fields | 200 with updated `data` | Admin |
| DELETE | `/api/applications/{id}` | Permanent deletion blocked to retain audit history | None | 409 | Admin |
| GET | `/api/psgc/regions` | Fetch Philippine regions through PSGC | None | `{"data":[...],"source":"PSGC API"}` | Public |
| POST | `/api/pipeline/run` | Run screening pipeline | None | Pipeline run JSON | Admin |

For POST/PUT/DELETE, obtain a token from `GET /api/csrf-token` in the same cookie session and send it in `X-CSRF-Token`. Fetch a fresh token after login. See `SECURITY_UPDATE.md`.

Application JSON fields: `full_name`, `email`, `contact_number`, `address`, `course`, `year_level`, `gwa`, `annual_income`.

## 8. External API

**PSGC API** – [https://psgc.cloud/api-docs](https://psgc.cloud/api-docs). Used to retrieve Philippine administrative regions. No API key is configured in this project. Calls run in the Python backend, use a five-second timeout, cache successful region data in memory and return a friendly HTTP 503 error if the provider is unavailable. Service code: `services/psgc.py`; route: `/api/psgc/regions`. Tests mock the request so they do not need internet access.

## 9. Payments

Not applicable. This scholarship system does not collect money or charge application fees.

## 10. Installation and local run (Windows CMD)

```bat
cd path\to\scholarship_management_system
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m scripts.seed
pip list
python -m unittest discover -s tests -v
pip freeze > requirements-lock.txt
python -m pipeline.run
python app.py
```

Open `http://127.0.0.1:5000`. Stop the server with `Ctrl+C`. For PowerShell, activate with `.venv\Scripts\Activate.ps1`. If `python` is not recognized, install Python 3.11 or newer and enable **Add python.exe to PATH**, then reopen CMD.

## 11. Environment variables

| Variable | Purpose | Example |
|---|---|---|
| `SECRET_KEY` | Flask session signing secret | long random value |
| `ADMIN_EMAIL` | Optional first admin email at startup | `admin@example.test` |
| `ADMIN_PASSWORD` | Optional first admin password | Set privately; never commit |
| `ADMIN_NAME` | Optional first admin display name | `Scholarship Coordinator` |
| `DATABASE_PATH` | SQLite database path | `scholarship.db` |

See `SECURITY_UPDATE.md` for local secret configuration. The app reads environment variables; do not commit `.env`, passwords, database files or API keys.

## 12. Database and sample data

SQLite tables: `users`, `applications`, `scholarship_settings`, `audit_logs`, `pipeline_results`, and `pipeline_runs`. The seed command is `python -m scripts.seed`. It creates fake sample accounts with hashed passwords: 20 applicant users, 20 administrator users, 20 applications and initial committee review records. All seeded accounts use the demo password `DemoPass123!`; these are classroom-only accounts and must not be used in production. The seed script skips existing accounts/records but sets demo criteria; run only against a disposable classroom database.

| Role/table | Seed count target |
|---|---:|
| Applicant users | 20 |
| Administrator users | 20 |
| Applications | 20 |
| Processed pipeline results | 20 |
| Coordinator audit entries | Only actual coordinator decisions |
| Pipeline run logs | 20 |

## 13. Testing

Run `python -m unittest discover -s tests -v`. Tests cover REST endpoints and status codes, access restrictions, validation, pipeline stages, duplicate cleanup, recursion helper, PSGC success and failure behavior. External HTTP is mocked. Save a fresh test log using:

```bat
python -m unittest discover -s tests -v 2> docs\test-results.txt
```

Capture a terminal screenshot and place it in `screenshots/`. Do not claim all tests pass until the command completes successfully on the presentation machine.

## 14. Deployment

Target: Render. Build command: `pip install -r requirements.txt`; start command: `gunicorn app:app`. Set `SECRET_KEY` to a strong generated secret in the host environment. Set `ADMIN_EMAIL`, `ADMIN_PASSWORD` and `ADMIN_NAME` securely if using automatic administrator creation. **Important:** Render free instances do not provide permanent local disk. SQLite data can be lost on restart/redeploy; use a persistent hosted database or a platform with persistent storage for the final live demo. After deployment, seed or provision the required sample data and test registration, login, application submission, admin review, REST endpoints and PSGC integration using the live URL.

## 15. AI slop vs engineered comparison

See `/compare`. Capture the original unreviewed draft at desktop and phone sizes, save it in `ai-slop/`, and capture the engineered version at the same sizes in `screenshots/`. The comparison must use actual screenshots and test evidence. The unreviewed version must never be deployed publicly.

| Area | Unreviewed first draft | Engineered version |
|---|---|---|
| Code structure | May mix routes and business logic | Separate modules for models, database, services and pipeline |
| Readability | Generic names or repeated logic | Named functions and focused classes |
| Validation | May trust browser fields | Server-side validation |
| Error handling | May show raw errors | Friendly form and API errors |
| Security | May hard-code secrets | Environment variables, hashed passwords and role checks |
| Accessibility | May miss labels or feedback | Semantic page structure and form feedback |
| Responsiveness | May overflow on phones | Bootstrap responsive layout |
| Performance | Unreviewed repeated work | Stage timing and focused database access |
| Tests | May lack tests | unittest coverage |
| Documentation | May lack setup details | README, pipeline and architecture docs |

## 16. AI usage disclosure

Disclose the AI tools used, what was generated or reviewed, and which parts were manually tested and changed by the group. Every member must be able to explain the submitted code without AI assistance during defense.

## 17. Contributors

Add each real group member's full name, GitHub username and contribution/role. Each member must make commits using an email connected to their GitHub account. Use feature branches and pull requests reviewed by another member.

---

## Presentation checklist

- Show the live deployed URL and complete applicant-to-admin workflow.
- Create a new account during the demo; log in as it and submit a valid application.
- Log in with sample applicant/admin accounts and show their records.
- Enter invalid data, edit and delete a record, and show the resulting validation/API responses.
- Show the architecture and pipeline pages; run the pipeline.
- Run `pip list`, `python -m unittest discover -s tests -v` and start the local Flask app.
- Show actual AI-slop/engineered screenshots, GitHub contributors and this README.


## Public information pages

- `/how-it-works` explains the applicant and administrator workflow in a README-style guide.
- `/compare` displays the UI before-and-after comparison.

## Sample login shortcuts

The login page provides buttons that fill the sample account credentials. Run `python -m scripts.seed` first to create these demonstration accounts. Both sample roles use `DemoPass123!`.

- Admin: `demo.admin01@example.test`
- Student: `demo.applicant01@example.test`

These are demonstration credentials. Disable or change seeded demo accounts before exposing a production deployment to the public.
