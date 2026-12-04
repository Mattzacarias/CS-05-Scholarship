# ELEC4 Case Study – Complete Local and Presentation Guide

This guide follows the ELEC4 requirements PDF. Target presentation time is 10–15 minutes, followed by 5–10 minutes of Q&A.

## A. Prepare the project on Windows CMD

1. Extract the final ZIP to a normal folder, for example `C:\ELEC4\scholarship_management_system`.
2. Open CMD and run:

```bat
cd /d C:\ELEC4\scholarship_management_system
py -3.11 --version
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
pip list
copy .env.example .env
```

3. Open `.env` in Notepad and set a long random `SECRET_KEY`. The seed command creates classroom demo accounts, so no admin password is required for the demo. Do not commit `.env`.
4. Initialize the sample data and verify it:

```bat
python -m scripts.seed
python -m pipeline.run
pip list
python -m unittest discover -s tests -v
```

5. Start Flask:

```bat
python app.py
```

6. Open `http://127.0.0.1:5000`. Keep the CMD window open while using the site. Stop it with `Ctrl+C`.

## B. Demo accounts

The seed script creates fictional accounts with hashed passwords. All seeded accounts use the classroom-only password `DemoPass123!`.

- Applicant: `demo.applicant01@example.test`
- Administrator: `demo.admin01@example.test`
- More accounts: change the final number from `01` through `20`.

Never use these shared sample credentials in a public production deployment. Create separate strong accounts for real deployment.

## C. Main workflow to demonstrate

1. Open the landing page and explain the purpose of the system.
2. Register a new applicant account using a new email address.
3. Log in as that applicant and submit a scholarship application.
4. Show the validation by entering a GWA outside 1.00–5.00 or a negative income, then correct it.
5. Explain that eligibility uses GWA, annual family income and residency rules.
6. Log out and sign in as `demo.admin01@example.test`.
7. Open Admin Dashboard, Applications, Rankings, Settings and Audit Trail.
8. Open an application, explain the weighted scores and record a decision with a written reason.
9. Show that the system prevents approval when the applicant does not meet the requirements.
10. Open `/architecture` and `/pipeline`. Run the pipeline and explain the six stages and their record counts.
11. Show the external API using `/api/psgc/regions`. It is called by the Python backend and cached in memory after the first successful response.

## D. REST API demonstration in Postman

First log in to the website as the appropriate user. To test protected endpoints in Postman, send the login request to `POST http://127.0.0.1:5000/login` as `x-www-form-urlencoded` with `email` and `password`; keep the returned session cookie for later requests.

Example application JSON:

```json
{
  "full_name": "Demo Student",
  "email": "demo.student@example.test",
  "contact_number": "09171234567",
  "address": "Angeles City, Pampanga",
  "course": "BS Information Technology",
  "year_level": "2nd Year",
  "gwa": 1.50,
  "annual_income": 90000
}
```

Try these requests:

- `GET /api/applications` – list the signed-in user's application (or all records for an admin).
- `POST /api/applications` – create an application as an applicant; expected status 201 for a new record.
- `GET /api/applications/1` – read a record as its owner or an admin.
- `PUT /api/applications/1` – update a record as an admin; use the complete application JSON.
- `DELETE /api/applications/1` – delete a record as an admin; expected status 204.
- `GET /api/psgc/regions` – fetch region data from the PSGC API.
- `POST /api/pipeline/run` – run the pipeline as an admin.

Use a deliberately invalid GWA such as `7` in POST/PUT to demonstrate HTTP 400 and field-level errors. Try accessing an admin endpoint as an applicant to demonstrate HTTP 403.

## E. Pipeline explanation

- **Acquire:** load submitted application rows from SQLite.
- **Validate:** reject missing fields and out-of-range GWA/income.
- **Clean:** normalize names and email addresses and remove duplicate email records in the processing batch.
- **Process:** evaluate the scholarship criteria, compute scores and rank qualified applicants.
- **Store:** save the processed result snapshot and pipeline-run log in SQLite.
- **Serve:** make results available to the dashboard/API.

Run from CMD with `python -m pipeline.run`. The same flow is shown on the admin-only `/pipeline` page and in `docs/pipeline.md`.

## F. Capture evidence

Save real screenshots in `screenshots/`:

- Applicant registration and login.
- Valid application submission and invalid field validation.
- Applicant dashboard.
- Admin dashboard, application detail, rankings, settings and audit trail.
- Architecture page and pipeline page after a successful run.
- Postman requests and responses for GET, POST, PUT, DELETE, invalid data and external API.
- `pip list` and passing `unittest` output.
- Desktop and phone screenshots of the engineered UI.

For the required AI Slop comparison, preserve the actual first unreviewed generated draft separately in `ai-slop/`, capture it at the same desktop and phone dimensions as the engineered version, run comparable tests against both versions, and document the actual failures. Do not use the placeholder in `/compare` as if it were a real screenshot.

## G. GitHub workflow

- Create one repository for the group and add every member as a collaborator.
- Each member sets `git config user.name` and `git config user.email` to details connected to their GitHub account.
- Each member commits their own work on a feature branch.
- Open pull requests and have another member review them.
- Never commit `.env`, `.venv/`, SQLite database files, credentials or API keys.
- Add all contributors, roles, live URL and screenshots to the README.

## H. Deployment preparation (Render example)

1. Push the project to GitHub without `.env` or any `.db` file.
2. Create a Render Web Service connected to the repository.
3. Build command: `pip install -r requirements.txt`.
4. Start command: `gunicorn app:app`.
5. Add `SECRET_KEY` as a generated secret in Render environment variables.
6. Add any optional `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NAME` values securely if automatic admin creation is needed.
7. Deploy, open the live URL, and test all main workflows and external API integration.
8. Provision the sample data on the deployed database. Do not rely on a local SQLite file: Render free services do not provide permanent local disk. Use a hosted persistent database or a platform/storage arrangement that preserves data across restarts.

## I. Suggested 10–15 minute presentation flow

| Time | What to present |
|---|---|
| 1–2 min | Problem, objectives and intended users |
| 2 min | Architecture page and pipeline diagram |
| 4–5 min | Live workflow: register, submit, validate, admin review, decision, API and PSGC integration |
| 1–2 min | Run unit tests, show `pip list`, run pipeline and start locally |
| 1–2 min | Actual AI Slop vs engineered UI/code evidence |
| 1–2 min | GitHub contributors, commit history and README |

## J. Questions to prepare for

- Why does a lower GWA mean better academic standing in this system?
- How are academic and financial scores calculated?
- Why do the academic and financial criteria classes inherit from the base criteria class?
- How does the system stop an unqualified applicant from being approved?
- Why are passwords hashed?
- What does each pipeline stage receive and return?
- What happens when the PSGC API is unavailable?
- Which REST endpoint is used to create, read, update and delete applications?
- How do the tests avoid depending on a live external API?
- Why should the live deployment use persistent database storage?
