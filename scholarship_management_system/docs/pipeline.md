# Scholarship Screening Pipeline

```mermaid
flowchart LR
 A[Acquire applications] --> B[Validate required fields and ranges]
 B --> C[Clean names and remove duplicate emails]
 C --> D[Process eligibility and weighted score]
 D --> E[(Store run log in SQLite)]
 E --> F[Serve rankings and dashboard]
 B -->|invalid| X[Validation error list]
```

1. **Acquire** reads application rows from SQLite (or accepts a supplied list for tests).
2. **Validate** checks required values, GWA and annual income.
3. **Clean** trims names, normalizes email addresses and removes duplicate emails.
4. **Process** evaluates eligibility and ranks qualified applications using configured criteria.
5. **Store** saves stage status, record counts and run duration in `pipeline_runs`.
6. **Serve** makes the result available to the dashboard and REST API.

Run with `python -m pipeline.run`.
