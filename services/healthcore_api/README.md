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

## Medical supply inventory

Inventory persistence uses PostgreSQL (including Supabase) through SQLModel. Set `DATABASE_URL` in the process environment or your untracked `.env` file to a PostgreSQL connection URL before starting inventory operations. Do not put credentials in source control or paste them into chat. The engine is lazy; app startup does not connect to the database. Inventory initialization creates only the `medical_supplies`, `supply_deliveries`, and `supply_consumptions` tables. Authentication accounts continue to live in TinyDB; no relational user table is created. Each authenticated TinyDB user has a stable internal UUID stored on movement records.

After configuring the database URL, initialize the inventory tables and optionally add the briefing's sample catalogue/movements with:

```bash
uv run python -m scripts.seed_inventory
```

The seed utility is idempotent and requires at least one existing TinyDB user so seeded movements can refer to a real user UUID. Current stock is calculated from delivery quantities minus consumption quantities; it is not stored on the supply record. Do not run the seed utility against production unless the sample rows are intended there.

All six `/inventory` routes require a bearer token:

- `GET /inventory/products` — list supplies with computed stock.
- `POST /inventory/products` — create a supply.
- `GET /inventory/products/{supply_id}` — retrieve a supply and computed stock.
- `POST /inventory/orders/inbound` — record a delivery.
- `POST /inventory/orders/outbound` — record a consumption; requests exceeding available stock are rejected without recording a movement.
- `GET /inventory/orders` — list delivery and consumption movements with nested supply details.

Database-backed acceptance checks should use a dedicated, non-production Supabase project. The automated inventory tests use isolated SQLite databases and do not require or mutate Supabase.

### Supabase verification (2026-12-20)

The root `.env` was loaded by both the application database accessor and seed command; `.env` is ignored by Git. The connection and inventory operations were verified without printing the URL. Initialization created only the three inventory tables. Schema inspection found no public PostgreSQL `user`/`users` table and no persisted `medical_supplies.current_stock` column.

The idempotent seed inserted **6 MedicalSupply, 4 SupplyDelivery, and 3 SupplyConsumption** records on its first run; a second run inserted **0** of each. Verified seeded balances from movement totals were: HCR-PPE-001 **150 − 25 = 125**, HCR-PPE-002 **80 − 10 = 70**, HCR-WND-001 **40 − 0 = 40**, and HCR-DIAG-001, HCR-DIAG-002, HCR-MED-001 each **0**. Movement rows had TinyDB user UUIDs.

All six authenticated API paths were exercised against Supabase: list products (200), create product (201), get product (200), inbound movement (201), outbound movement (201), and list orders (200). Invalid consumption type and clinic ID returned 422. Over-consumption returned 400 with the required message and did not add a movement. A two-request concurrent attempt to consume one available unit returned one 201 and one 400; exactly one consumption committed and resulting stock was zero. The live checks used unique synthetic test records and did not delete or alter seeded/unrelated rows. Those additive smoke-test records remain in the database; observed final counts after these checks were 8 supplies, 6 deliveries, and 5 consumptions.

Repository Python tests and coverage, and frontend test/build outcomes are recorded in the root `TESTING.md`; frontend commands could not run in the current shell because npm/Node is unavailable there.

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
