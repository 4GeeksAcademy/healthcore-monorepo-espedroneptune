# HealthCore Operations Backoffice

Internal operations dashboard built with React (JavaScript), Vite, and Tailwind CSS v4. It presents sample billing denial, no-show, and CME reporting; provides a supplier directory backed by the local supplier API; and embeds the Talent Pipeline candidate workspace.

## Requirements

- Node.js and npm
- For supplier management, the supplier API should be running at `http://localhost:8000` (or set `VITE_SUPPLIER_API_URL` to its `/api/v1` base URL).
- For the Talent Pipeline, the configured candidate REST API must be reachable (defaults to `https://playground.4geeks.com/tracker/api/v1`; override with `VITE_API_BASE_URL`).

## Install and run

```sh
npm install --no-package-lock
npm run dev
```

Vite binds to `0.0.0.0:5173`. To use another port, run `npm run dev -- --port 5174`.

## Build and preview

```sh
npm run build
npm run preview
```

The operations dashboard uses synthetic sample records only. Supplier create, list, filtering, rate edits, activation/suspension, and deletion use the supplier API. Talent Pipeline is available from Administration and retains candidate search, filters, profiles, registration/editing, status/stage updates, and notes. Its components, API client, and styles live in `src/talent-pipeline/` as part of this backoffice app. Incident Analysis processes uploaded CSV in memory, displays and exports aggregate metrics only, and keeps results in the API process scoped to an HttpOnly session cookie. It does not persist patient-level data. The analyzer accepts files up to 10 MB; use synthetic data during development and testing. The application does not persist dashboard sample records or send patient data.