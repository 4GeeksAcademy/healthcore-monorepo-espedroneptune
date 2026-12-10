# HealthCore Operations Backoffice

Internal operations dashboard built with React (JavaScript), Vite, and Tailwind CSS v4. It presents sample billing denial, no-show, and CME reporting; provides a supplier directory backed by the local supplier API; embeds the Talent Pipeline candidate workspace; and requires a HealthCore account for all operations views.

## Requirements

- Node.js and npm
- The HealthCore API should be running at port `8000`. Set `VITE_HEALTHCORE_API_URL` only when the API is not available through the Vite same-origin proxy (default); the value is the API origin, e.g. `https://api.example.com`.
- For supplier management, set `VITE_SUPPLIER_API_URL` only to override its default same-origin `/api/v1` base URL.
- For the Talent Pipeline, the configured candidate REST API must be reachable (defaults to `https://playground.4geeks.com/tracker/api/v1`; override with `VITE_API_BASE_URL`).

## Install and run

```sh
npm install --no-package-lock
npm run dev
```

Vite binds to `0.0.0.0:5173`. To use another port, run `npm run dev -- --port 5174`.

In Codespaces, start the FastAPI app from the repository root in a second terminal, forward port `8000`, then run this UI and open forwarded port `5173`. Port `5173` is included in `.devcontainer/devcontainer.json`. The Vite server proxies `/auth`, `/users`, `/profiles`, and `/api` to `http://localhost:8000`; the browser therefore uses same-origin requests without needing CORS configuration for the development proxy. Configure `SECRET_KEY` in the backend environment before starting it.

## Authentication and account access

- **Public routes:** `/login`, `/register`, `/forgot-password`, and `/reset-password`.
- **Protected routes:** `/` (operations dashboard), `/suppliers`, `/incidents`, `/talent-pipeline` and its candidate subroutes, `/account/profile`, and `/account/change-password`.
- Register with email and a password of at least 8 characters; name, phone, and address are optional. Registration creates a regular user account and profile, then attempts login. Role assignment is never offered by the UI or sent to `POST /users`.
- Sign in calls `POST /auth/login` with JSON `{ email, password }`. The API supports JSON and Swagger form data. The returned bearer token is stored in browser `localStorage` under `healthcore_access_token`.
- On loading a protected view, the app calls `GET /auth/me` to validate the saved token. The shared API client adds `Authorization: Bearer <token>` to HealthCore protected API requests. A 401 clears authentication and sends the user to `/login`; a 403 remains a permission error and does not log the user out. Talent Pipeline continues to use its configured external API without sending the HealthCore token.
- Profile settings at `/account/profile` read account and linked profile data from `GET /auth/me`; profile fields update through `PUT /profiles/me`. Email is read-only.
- Forgot-password submits an email to `POST /auth/forgot-password`; the UI shows a generic confirmation. Reset links open `/reset-password`, where the token is read into component memory and removed from the address bar before submission. The reset token is never stored in localStorage. Reset tokens expire after 15–60 minutes and can only be used once.
- Authenticated users can change their password at `/account/change-password`; the API verifies the current password and revokes outstanding reset links.
- **Log out** clears the token and in-memory user state, then navigates to `/login`. The next protected view requires a new valid login.
- The public marketing website at `uis/website/` remains a separate app with no authentication checks or token dependency.

Authentication uses localStorage as required for this milestone. Treat this as a client-side bearer-token approach: do not store secrets or patient data there, and use HTTPS outside local development.

## Build and preview

```sh
npm run build
npm run preview
```

The operations dashboard uses synthetic sample records only. Supplier create, list, filtering, rate edits, activation/suspension, and deletion use the supplier API. Talent Pipeline is available from Administration and retains candidate search, filters, profiles, registration/editing, status/stage updates, and notes. Its components, API client, and styles live in `src/talent-pipeline/` as part of this backoffice app. **Incident Manager** is an authenticated operational register for creating, filtering, viewing, and transitioning incidents. Before any incident fields, it warns users not to enter patient names, dates of birth, medical record numbers, or contact details; only opaque internal identifiers may be used when a patient reference is necessary. This warning is a safeguard and does not by itself guarantee regulatory compliance. Avoid logging raw incident descriptions. Incident summaries derive USA/UK totals and open counts from branch; there is no severity/critical classification and automatic compliance alerts remain out of scope. Resolved time and duration are shown only when known; historical records are not assigned invented resolution times. Incident API requests use the shared authenticated client and persisted TinyDB records. The legacy CSV aggregate analyzer remains available through its API for existing clients but is no longer the backoffice incident view. The application does not persist dashboard sample records or send patient data.

Incident records are stored locally in `services/healthcore_api/incidents_db.json` during development. To optionally load the approved anonymized legacy dataset, place `incidents-healthcore.csv` at the repository root and run `uv run --no-project python scripts/seed_incidents.py`; import validation, transformations, idempotency, and expected metrics are described in `Centralized_Incident_Manager.md`. The CSV is not included in this workspace, so no historical records or expected metric totals have been loaded or verified.

## Tests and validation

From the repository root, install Python test dependencies and run backend tests with:

```sh
uv sync --extra test --no-install-project
uv run --no-project pytest -q services/healthcore_api/tests services/api/test_incident_analysis.py
```

From this directory, run the production frontend build with `npm run build`. Manual integration checks should cover registration/login, refresh persistence, protected-route redirects, supplier and incident API calls with a bearer token, profile updates, logout, and opening the separate public website without signing in.