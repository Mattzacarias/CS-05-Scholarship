# DAYEWISKO security update

Install these files over the matching files in the original scholarship_management_system directory. No database or local environment file is included. Stop Flask first; back up code and SQLite. No new Python dependencies are required beyond requirements.txt.

## Local configuration

Use PowerShell in the project directory with the existing virtual environment activated:

```powershell
$env:SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
$env:APP_ENV = 'development'
python app.py
```

This secret is for the current terminal only; do not share it or commit it. For stable sessions across terminal restarts, privately put a generated secret in an ignored `.env` file or set it through the host environment. Without a configured local secret, each process gets a fresh random secret and old cookies expire. The old hardcoded fallback is no longer accepted. Log in again after updating. Debug is off by default (opt-in locally via `APP_DEBUG=1`). HTTPS deployment requires `APP_ENV=production` (or Render's `RENDER=true`) and a private stable `SECRET_KEY` of at least 32 characters. Secure cookies are enabled in production. Do not use production HTTPS settings on localhost HTTP. Session lifetime is configured to two hours; session changes can refresh the signed cookie. This is not server-side session revocation or a strict absolute timeout.

## Tests

```powershell
python -m py_compile app.py database.py verify_activity_logging.py
python -c "import database as db; db.init_db(); print('Database ready')"
python verify_activity_logging.py
python -m pytest -q
python -m unittest discover -s tests -v
```

The tests create temporary databases. The earlier `test_coordinator_workflow.py` uses a copy of the live database and requires an awaiting, eligible application; it is not a suitable default test after the demo queue has been emptied. The new isolated tests cover return/re-evaluation instead. Do not run demo seeding on live records.

## Cookie-authenticated REST API

Clients must retain the same session cookie across requests. Obtain a token from GET `/api/csrf-token` before login; submit it as `csrf_token` in the form or `X-CSRF-Token` header. Obtain a fresh token after login (login clears the previous session). Include the token header on API POST, PUT and DELETE. The server validates the token, not just the presence of a header. Unauthenticated protected API mutations return 401; authenticated mutations with missing/invalid tokens return 403. Unauthorized record access returns 403; permanent deletion by a coordinator with a valid token returns 409. Existing authorized reads do not need a token. Final public decision remarks are visible to the owner; internal return notes are omitted from non-admin API responses before a final decision.

## Workflow changes

- New submissions create their first available review cycle in the same transaction. Startup initializes missing legacy queue records; viewing `/committee` no longer writes queue records.
- Registered conflicts are hidden from the reviewer's available queue. Previously claimed conflicted reviews can still be released. Both claim and submission are blocked by the database. A late conflict on an already submitted review requires coordinator return rather than final approval/rejection. Registry remains manually maintained; undeclared identities and relationships cannot be automatically identified.
- `/pipeline` GET displays the last saved stage report; its button sends a protected POST. Detailed validation notes from previous runs are not persisted in the existing database schema. Counts reflect the last stored result snapshot, not necessarily current application data. The JSON pipeline POST remains available. Corrected qualified count to count eligible records only.
- The old decision form is replaced by a link to the coordinator queue. Demo seeding no longer attempts a deprecated direct `For Review` decision; original decision records are preserved.
- No changes to scholarship weights, existing final decisions, or applicant personal data are intended. Manual testing of the local project is still necessary. No full production security certification: login throttling, server-side session revocation, comprehensive security event logging, persistent hosting and declared-conflict administration remain follow-up work.


## Supporting document uploads

The application accepts PDF, JPG, JPEG and PNG files up to 5 MB each. The upload handler checks both the file extension and the file signature, stores files under `UPLOAD_FOLDER` (default: `instance/private_uploads`) with random generated filenames, and exposes files only through an authenticated, role-checked download route. Do not set `UPLOAD_FOLDER` to `static` or another public directory. Configure persistent private storage and backups before accepting real applicant documents in production.
