# HealthCore API

The HealthCore API is a modular FastAPI monolith. The supplier domain is currently implemented; the other architecture-proposal domains remain planned.

## Structure

```text
services/healthcore_api/
├── main.py                 # FastAPI app, middleware, router registration
├── config.py               # Environment-backed configuration
├── routers/suppliers.py    # Supplier HTTP endpoints
├── schemas/suppliers.py    # Pydantic request/response contracts
├── database/suppliers.py   # TinyDB persistence
├── database/seed.py        # Seed data utility
├── tests/                  # API tests
├── models/                 # Domain persistence models (future)
├── services/               # Business logic (future)
├── middleware/             # Shared middleware (future)
└── utils/                  # Shared backend helpers (future)
```

## Run locally

From the repository root, install the dependencies declared in `pyproject.toml` and start the server:

```bash
python -m pip install fastapi uvicorn pydantic tinydb
python -m uvicorn services.healthcore_api.main:app --host 127.0.0.1 --port 8000
```

Swagger UI is available at `http://localhost:8000/docs`. The TinyDB file is created at `services/healthcore_api/db.json` when first accessed. Seed initial supplier data in another root-level terminal with:

```bash
python -m services.healthcore_api.database.seed
```

The backoffice is a separate React/Vite app under `uis/backoffice`. Its supplier screen uses `http://localhost:8000/api/v1` by default; set `VITE_SUPPLIER_API_URL` to override that API base URL. Configure allowed browser origins with `HEALTHCORE_CORS_ORIGINS` as a JSON array, for example `HEALTHCORE_CORS_ORIGINS='["https://backoffice.example.com","https://admin.example.com"]'`. The defaults allow `http://localhost:5173`, `http://127.0.0.1:5173`, `http://localhost:5174`, and `http://127.0.0.1:5174`.

## Versioned endpoints

- `GET /api/v1/health`
- `POST /api/v1/suppliers`
- `GET /api/v1/suppliers` (optional `country` and `category` filters)
- `GET /api/v1/suppliers/{id}`
- `PATCH /api/v1/suppliers/{id}/rate`
- `PATCH /api/v1/suppliers/{id}/status`
- `DELETE /api/v1/suppliers/{id}`

Supplier requests use `categories` as a non-empty list. Country/currency must match (`USA`/`USD` or `UK`/`GBP`); rates must be positive. Responses include `id` and `updated_at`.

## Tests

Install `pytest` in the development environment, then run from the repository root:

```bash
python -m pytest -q services/healthcore_api/tests
```
