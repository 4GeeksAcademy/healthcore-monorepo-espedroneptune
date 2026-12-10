# HealthCore API

The HealthCore API is a modular FastAPI monolith. Supplier management, TinyDB-backed accounts/profiles, and the JWT-protected incident-analysis routes use the same authentication dependency. Incident analysis is defined in `services/api/main.py` and remains runnable as its own FastAPI app for its isolated tests; its router is also mounted in the main HealthCore app.

The main API exposes `POST /auth/login`, `GET /auth/me`, `POST /users`, `GET /profiles/me`, `PUT /profiles/me`, and the supplier and incident routes below. This lets the backoffice use one same-origin API server for protected HealthCore requests.

## Structure

```text
services/healthcore_api/
├── main.py                  # FastAPI app and router registration
├── config.py                # Environment-backed configuration
├── auth_dependencies.py     # OAuth2 bearer JWT validation
├── routers/                 # Auth, users, profiles, suppliers
├── schemas/                 # Pydantic request/response contracts
├── database/auth.py         # TinyDB users and profiles
├── database/suppliers.py    # TinyDB suppliers
├── services/auth.py         # Account/profile business logic
├── database/seed.py        # Seed data utility
├── tests/                  # API tests
├── models/                 # Domain persistence models (future)
├── services/               # Business logic (future)
├── middleware/             # Shared middleware (future)
└── utils/                  # Shared backend helpers (future)
```

## Run locally

From the repository root, use uv to install project/test dependencies, create the environment file, and launch the API:

```bash
uv sync --extra dev --no-install-project
cp .env.example .env
openssl rand -hex 32  # copy output into SECRET_KEY in .env
uv run --no-project uvicorn services.healthcore_api.main:app --host 0.0.0.0 --port 8000 --reload
```

Open forwarded port 8000 and visit its Codespaces URL with `/docs` (or `http://localhost:8000/docs` locally). Configure `SECRET_KEY` and `ACCESS_TOKEN_EXPIRE_MINUTES` in `.env` or the process environment. Never commit the real `.env`; it is gitignored. Optional `HEALTHCORE_CORS_ORIGINS` is a JSON array. User/profile records are stored exclusively in `services/healthcore_api/auth_db.json` (TinyDB tables); suppliers remain in `db.json`. No user/profile relational database tables are created. Seed supplier data with:

```bash
uv run python -m services.healthcore_api.database.seed
```

The backoffice is a separate React/Vite app under `uis/backoffice`. Its supplier screen uses `http://localhost:8000/api/v1` by default; set `VITE_SUPPLIER_API_URL` to override that API base URL. Configure allowed browser origins with `HEALTHCORE_CORS_ORIGINS` as a JSON array, for example `HEALTHCORE_CORS_ORIGINS='["https://backoffice.example.com","https://admin.example.com"]'`. The defaults allow `http://localhost:5173`, `http://127.0.0.1:5173`, `http://localhost:5174`, and `http://127.0.0.1:5174`.

## Authentication flow and endpoints

`POST /users` registers an account at the `user` role, hashes its password with bcrypt, and creates a linked profile. Registration never accepts role assignment. `POST /auth/login` verifies the bcrypt hash and returns a signed HS256 JWT with the TinyDB user ID in `sub` and an `exp` claim. Tokens expire per `ACCESS_TOKEN_EXPIRE_MINUTES`. Send `Authorization: Bearer <access_token>` to protected routes. Inactive accounts cannot log in or use an existing token.

- `POST /users` — public registration; optional profile fields may be flat (`name`, `phone`, `address`) or nested under `profile`.
- `POST /auth/login` — JSON email/password or Swagger OAuth2 form (`username` is the email).
- `POST /auth/forgot-password` — accepts `{ "email": "..." }`; always returns the same public response for known and unknown addresses. A configured Resend provider sends a reset link for active accounts.
- `POST /auth/reset-password` — accepts `{ "token": "...", "new_password": "..." }`; reset tokens are purpose-bound, expire after `PASSWORD_RESET_EXPIRE_MINUTES` (15–60 minutes), are stored server-side by hashed token ID, and are one-time use. Requesting another link, changing a password, or completing a reset invalidates existing links.
- `POST /auth/change-password` — authenticated; accepts `{ "current_password": "...", "new_password": "..." }`.
- `GET /auth/me` — current user's email, role, and profile.
- `GET /users` — protected user list.
- `GET /users/{user_id}` — protected; owner or admin only.
- `PUT /users/{user_id}` — owner/admin; only admins can change roles.
- `DELETE /users/{user_id}` — owner/admin; deletes linked profile.
- `GET /profiles/me`, `PUT /profiles/me` — authenticated user's own profile.

### Swagger UI

Open `/docs`, click **Authorize**, and enter the registered email in the OAuth2 form's `username` field plus its password. Swagger obtains the token from `/auth/login` and includes it for protected requests. Alternatively, call the JSON login endpoint and paste `Bearer <token>` into Authorize. Requests without authorization return 401.

### Password recovery email configuration

Set `PASSWORD_RESET_SECRET_KEY` to a strong random secret that is **different** from `SECRET_KEY`, set `FRONTEND_BASE_URL` to the browser-accessible backoffice origin, and configure `RESEND_API_KEY` and `EMAIL_FROM` with a verified sender in Resend. Generate separate secrets with `openssl rand -hex 32`. The `.env.example` file lists the variables. For local development, use `FRONTEND_BASE_URL=http://localhost:5173`; in Codespaces, use the forwarded UI origin so users opening email links reach the correct app. Recovery email delivery uses Resend's HTTPS API; no token or reset URL is returned from the API. If Resend is unconfigured or fails, the public response remains generic and no usable token is left active. Recovery requests are throttled in memory per source IP and email; use a shared rate-limit store at scale.

## Existing protected endpoints

Every supplier route requires a bearer token: `POST /api/v1/suppliers`, `GET /api/v1/suppliers`, `GET /api/v1/suppliers/{supplier_id}`, `PATCH /api/v1/suppliers/{supplier_id}/rate`, `PATCH /api/v1/suppliers/{supplier_id}/status`, and `DELETE /api/v1/suppliers/{supplier_id}`. The incident routes `POST /api/incidents/analyze` and `GET /api/incidents/results/export` also require a bearer token; their temporary aggregate results are scoped by authenticated user ID in process memory. `/api/v1/health` remains public.

## Incident register

Authenticated operational records are available under `/api/incidents`. The summary derives country from branch (the three UK branches map to UK; all other valid branches, including `central`, map to USA) and returns total/open counts. Severity or criticality is not inferred, and automatic compliance alerts are out of scope. A resolution timestamp is recorded only on the valid `in_progress` → `resolved` transition; duration is returned in seconds only when both timestamps are known. Legacy records without `resolved_at` remain unknown. The interface warns users before entering any incident fields not to enter patient names, dates of birth, medical record numbers, or contact details, and to use only opaque internal identifiers. This warning does not itself guarantee regulatory compliance. Raw incident descriptions must not be logged.

## Supplier endpoint details

- `GET /api/v1/health`
- `POST /api/v1/suppliers`
- `GET /api/v1/suppliers` (optional `country` and `category` filters)
- `GET /api/v1/suppliers/{id}`
- `PATCH /api/v1/suppliers/{id}/rate`
- `PATCH /api/v1/suppliers/{id}/status`
- `DELETE /api/v1/suppliers/{id}`

Supplier requests use `categories` as a non-empty list. Country/currency must match (`USA`/`USD` or `UK`/`GBP`); rates must be positive. Responses include `id` and `updated_at`.

## Tests

Run all Python tests from the repository root:

```bash
uv run --no-project pytest -q services/healthcore_api/tests services/api/test_incident_analysis.py
```
