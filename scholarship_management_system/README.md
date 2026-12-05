# DAYEWISKO

**Every Potential Deserves Recognition.**

A Python Flask system for scholarship application submission, eligibility screening, weighted ranking, coordinator decisions and audit tracking.

**Live URL:** _add the Render URL here after the first deploy_. **Case study:** CS-05 – Scholarship Application Screening and Ranking.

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
| GET | `/api/psgc/provinces` | List provinces (plus Metro Manila) for the application form address picker | None | `{"data":[{"code":"0305400000","name":"Pampanga"}],"source":"PSGC API"}` | Public |
| GET | `/api/psgc/provinces/{code}/cities` | Cities and municipalities inside one province (400 bad code, 404 unknown province, 503 service down) | None | `{"data":[{"code":"0330100000","name":"City of Angeles","type":"City"}],"source":"PSGC API"}` | Public |
| POST | `/api/pipeline/run` | Run screening pipeline | None | Pipeline run JSON | Admin |

For POST/PUT/DELETE, obtain a token from `GET /api/csrf-token` in the same cookie session and send it in `X-CSRF-Token`. Fetch a fresh token after login. See `SECURITY_UPDATE.md`.

Application JSON fields: `full_name`, `email`, `contact_number`, `address`, `course`, `year_level`, `gwa`, `annual_income`.

## 8. External API

**PSGC API** – [https://psgc.cloud/api-docs](https://psgc.cloud/api-docs). The official Philippine Standard Geographic Code (Philippine Statistics Authority) list of regions, provinces, cities and municipalities. No API key is needed.

**How it is used:** the application form has a **Province → City/Municipality → Barangay** address picker. Choosing them fills the normal address field as `Barangay, City, Province` (for example `Barangay 1, City of Angeles, Pampanga`), which is what the residency rule checks. The applicant can still edit or type the address by hand.

- The browser never calls PSGC. It calls our own endpoints (`/api/psgc/provinces`, `/api/psgc/provinces/{code}/cities`), and the Flask backend (`services/psgc.py`) calls `psgc.cloud` using the standard library `urllib`.
- Each request has a 5-second timeout. Provinces, cities and municipalities are cached in memory after the first successful call, to stay within free-use limits.
- Failures (timeout, bad status, unexpected JSON) raise `PSGCServiceError` and the API returns a friendly `503`; the form then shows a message and the applicant types the address manually. Bad province codes return `400`, unknown ones `404`.
- Province and city codes share their first five digits. Independent cities with their own codes (for example Angeles, Olongapo, Cebu City, Puerto Princesa, Zamboanga City) are mapped to their province in `INDEPENDENT_CITY_PROVINCE`, and Metro Manila is added as its own entry because PSGC lists no provinces for it.
- Garbled accents returned by the API (for example `Mu\u00c3\u00b1oz`) are repaired by `clean_name()`.
- Barangays are typed by the applicant. Loading the national barangay list from the server is slow and not suitable for a free-tier service.
- Code: `services/psgc.py`, routes in `app.py`, browser script `static/js/psgc-address.js`, markup in `templates/application_form.html`. Tests: `tests/test_psgc_picker.py` (external HTTP is mocked, so they need no internet).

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

Open `http://127.0.0.1:8000`. Stop the server with `Ctrl+C`. For PowerShell, activate with `.venv\Scripts\Activate.ps1`. If `python` is not recognized, install Python 3.11 or newer and enable **Add python.exe to PATH**, then reopen CMD.

## 11. Environment variables

| Variable | Purpose | Example |
|---|---|---|
| `SECRET_KEY` | Flask session signing secret | long random value |
| `ADMIN_EMAIL` | Optional first admin email at startup | `admin@example.test` |
| `ADMIN_PASSWORD` | Optional first admin password | Set privately; never commit |
| `ADMIN_NAME` | Optional first admin display name | `Scholarship Coordinator` |
| `DATABASE_PATH` | SQLite database path | `scholarship.db` |
| `APP_ENV` | Set to `production` on the host (secure cookies, strong `SECRET_KEY` required) | `production` |
| `AUTO_SEED` | `true` re-creates the demo data at start-up when the database has no demo applicants (needed on Render's free plan, which has no permanent disk) | `false` locally, `true` on Render |

See `SECURITY_UPDATE.md` for local secret configuration. The app reads environment variables; do not commit `.env`, passwords, database files or API keys.

## 12. Database and sample data

SQLite tables: `users`, `applications`, `scholarship_settings`, `committee_reviews`, `final_decisions`, `audit_logs`, `activity_logs`, `committee_conflicts`, `pipeline_results` and `pipeline_runs`. Roles: `applicant`, `committee` (committee member) and `admin` (scholarship coordinator).

The seed command is `python -m scripts.seed`. It is safe to run again. Every record is fake and every password is hashed. The review history is created through the same functions the website uses (claim, committee evaluation, coordinator decision), so no business rule is bypassed and the audit trail is consistent: 13 applications Approved, 4 Rejected, and 3 Returned by the coordinator. Two of the returned applications then get a second evaluation from a different committee member, so 2 applications are waiting in the coordinator review queue and 1 is waiting in the committee queue. The live demo always has work for both roles.

| Role / table | Seeded records |
|---|---:|
| Applicant users | 20 |
| Committee-member users | 20 |
| Coordinator (admin) users | 20 |
| Applications | 20 |
| Committee reviews (19 submitted, 3 returned, 1 waiting in the committee queue) | 23 |
| Final coordinator decisions | 20 |
| Audit-trail entries | 20 |
| Activity-log entries | 84 |
| Committee conflict declarations | 20 |
| Processed pipeline results | 20 |
| Pipeline run logs | 20 |

**Automatic seeding on hosts with no permanent disk.** Render's free plan resets the SQLite file on every restart or redeploy. With `AUTO_SEED=true`, `bootstrap()` in `app.py` calls `seed_if_empty()` from `scripts/seed.py` at start-up. It seeds only when the database holds fewer than 20 applicant accounts, so a normal restart does not duplicate data.

**Test accounts** (demo password for all: `DemoPass123!`): applicant `demo.applicant01@example.test` to `demo.applicant20@example.test`; committee `demo.committee01@example.test` to `demo.committee20@example.test`; coordinator `demo.admin01@example.test` to `demo.admin20@example.test`. These are classroom-only accounts; never reuse the password anywhere else.

## 13. Testing

Run `python -m pytest` (111 tests, including the seed and auto-seed tests in `tests/test_seed.py`) or `python -m unittest discover -s tests -v` (15 tests). Tests cover REST endpoints and status codes, access restrictions, validation, pipeline stages, duplicate cleanup, recursion helper, PSGC success and failure behavior. External HTTP is mocked. Save a fresh test log using:

```bat
python -m unittest discover -s tests -v 2> docs\test-results.txt
```

Capture a terminal screenshot and place it in `screenshots/`. Do not claim all tests pass until the command completes successfully on the presentation machine.

## 14. Deployment

Platform: Render (free web service), using `render.yaml` in the repository root (Blueprint).

1. Push the repository to GitHub.
2. In Render choose **New > Blueprint**, select the repository and apply. `render.yaml` sets the root directory to `scholarship_management_system`, the build command `pip install -r requirements.txt`, and the start command `gunicorn app:app --workers 1 --timeout 120`. One worker avoids two processes seeding the database at the same time.
3. When asked, enter `ADMIN_PASSWORD` privately. `SECRET_KEY` is generated by Render. `APP_ENV=production` and `AUTO_SEED=true` are already in the blueprint.
4. After the first deploy open the live URL, wait for the free instance to wake (about a minute), and check the start-up log for `Auto-seed: demo data created`.
5. Test on the live URL: register a new applicant, log in as a seeded applicant, committee member and coordinator, submit an application, claim and evaluate it, record a decision, call the REST endpoints and `/api/psgc/regions`.

Free-tier limits: the instance sleeps after 15 minutes without traffic, and there is no permanent disk, so the database is rebuilt from the seed after each restart. Anything created during a demo (such as a new user) is lost when the instance restarts. Open the site a few minutes before presenting.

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

The login page provides buttons that fill the sample account credentials. Run `python -m scripts.seed` first to create these demonstration accounts. All sample roles use `DemoPass123!`.

- Coordinator: `demo.admin01@example.test`
- Committee member: `demo.committee01@example.test`
- Applicant: `demo.applicant01@example.test`

These are demonstration credentials. Disable or change seeded demo accounts before exposing a production deployment to the public.
