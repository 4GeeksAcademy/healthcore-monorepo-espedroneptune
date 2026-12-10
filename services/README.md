# Services

The FastAPI application is composed in `healthcore_api/main.py`. Protected incident management is available under `/api/incidents` and uses the existing JWT `CurrentUser` dependency and a separate TinyDB store (`services/healthcore_api/incidents_db.json`).

## Incident manager

- `POST /api/incidents`: create an incident (new incidents start as `open`).
- `GET /api/incidents`: list/filter by `status`, `category`, `origin`, `branch`, `date_from`, and `date_to`.
- `GET /api/incidents/{id}`: retrieve a record.
- `PATCH /api/incidents/{id}/status`: transition only through the documented lifecycle.
- `GET /api/incidents/summary`: count incidents by status, category, origin, branch, and derived country (UK for London City, London West, and Manchester Central; USA for all other valid branches), including total and open counts per country. No severity or "critical" classification is defined.
- A successful `in_progress` → `resolved` transition records `resolved_at`; response records include the calculated duration in seconds when both timestamps are known. Existing resolved records with no timestamp remain unknown rather than being backfilled.

All endpoints require the standard HealthCore bearer token. Incident request validation uses a 400 response with the common error envelope. Keep patient names, dates of birth, medical record numbers, and contact information out of all incident fields; the UI provides an explicit warning before any incident information is entered and directs users to use only opaque internal identifiers. The warning is a safeguard, not a guarantee of regulatory compliance. Avoid logging raw titles or descriptions. Automatic compliance alerts are out of scope.

Historical import is an explicit CLI operation: place the approved, anonymized `incidents-healthcore.csv` at the repository root and run `uv run --no-project python scripts/seed_incidents.py`. The script reuses the analyzer's validation rules, transforms validated fields, uses stable CSV `incident_id` keys (or title/date fallback when the column is absent), and prints only row numbers and safe validation reason codes. The repository currently does not include that CSV, so the import has not been run and expected historical counts have not been verified.

Run incident and analyzer tests with `uv run --no-project pytest -q services/healthcore_api/tests services/api/test_incident_analysis.py`.
# `services` folder

This folder contains **all the backend services** (APIs and background workers) related to the company for the cross-functional AI Engineering project.

The HealthCore API is implemented as a modular monolith in [`healthcore_api/`](./healthcore_api/). Its `main.py` creates the FastAPI app, and domain endpoint modules live under `routers/` (for example, `routers/suppliers.py`). Schemas, database access, and tests are grouped into their own subfolders. The package uses an underscore in its directory name so it can be imported by Python.

Each subfolder inside `services/` should correspond to one service and include its technical and functional documentation.

- **Main purpose**: to centralize all the backend logic, APIs, and queue consumers that support the company's use cases.
- **Recommendation**: document in this file (or in sub-READMEs) the services you add, their objective, the technology used, and how to run them.

## Incident analysis API

`services/api/` contains a FastAPI endpoint for aggregate-only HealthCore incident CSV analysis. Run it from the repository root with `python -m uvicorn services.api.main:app --reload`. The upload endpoint accepts UTF-8 CSV at `POST /api/incidents/analyze` (10 MB maximum); results are held in process memory by a short-lived HttpOnly browser session cookie and are available as an aggregate CSV at `GET /api/incidents/results/export`. No source rows or patient identifiers are persisted. Cached aggregate entries expire after one hour. Run synthetic tests with `python -m pytest services/api/test_incident_analysis.py` after installing the `test` extra (`pip install -e '.[test]'`).

> _Spanish version: [README.es.md](./README.es.md)._
