# `services` folder

This folder contains **all the backend services** (APIs and background workers) related to the company for the cross-functional AI Engineering project.

Each subfolder inside `services/` must correspond to **one specific service** (for example: `admin-api`, `data-processor-worker`) and include its own technical and functional documentation.

- **Main purpose**: to centralize all the backend logic, APIs, and queue consumers that support the company's use cases.
- **Recommendation**: document in this file (or in sub-READMEs) the services you add, their objective, the technology used, and how to run them.

## Incident analysis API

`services/api/` contains a FastAPI endpoint for aggregate-only HealthCore incident CSV analysis. Run it from the repository root with `python -m uvicorn services.api.main:app --reload`. The upload endpoint accepts UTF-8 CSV at `POST /api/incidents/analyze` (10 MB maximum); results are held in process memory by a short-lived HttpOnly browser session cookie and are available as an aggregate CSV at `GET /api/incidents/results/export`. No source rows or patient identifiers are persisted. Cached aggregate entries expire after one hour. Run synthetic tests with `python -m pytest services/api/test_incident_analysis.py` after installing the `test` extra (`pip install -e '.[test]'`).

> _Spanish version: [README.es.md](./README.es.md)._
