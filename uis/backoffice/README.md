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

In Codespaces, start the FastAPI app from the repository root in a second terminal, forward port `8000`, then run this UI and open forwarded port `5173`. The Vite server proxies `/auth`, `/users`, `/profiles`, and `/api` to `http://localhost:8000`; the browser therefore uses same-origin requests without needing CORS configuration for the development proxy. Configure `SECRET_KEY` in the backend environment before starting it.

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

The operations dashboard uses synthetic sample records only. Supplier create, list, filtering, rate edits, activation/suspension, and deletion use the supplier API. Talent Pipeline is available from Administration and retains candidate search, filters, profiles, registration/editing, status/stage updates, and notes. Its components, API client, and styles live in `src/talent-pipeline/` as part of this backoffice app. Incident Analysis processes uploaded CSV in memory, displays and exports aggregate metrics only, and keeps temporary results in API process memory keyed by authenticated user ID with a one-hour expiry. It does not persist patient-level data. The analyzer accepts files up to 10 MB; use synthetic data during development and testing. The application does not persist dashboard sample records or send patient data.

## Tests and validation

From the repository root, install Python test dependencies and run backend tests with:

```sh
uv sync --extra test --no-install-project
uv run pytest -q services/healthcore_api/tests services/api/test_incident_analysis.py
```

From this directory, run the production frontend build with `npm run build`. Manual integration checks should cover registration/login, refresh persistence, protected-route redirects, supplier and incident API calls with a bearer token, profile updates, logout, and opening the separate public website without signing in.