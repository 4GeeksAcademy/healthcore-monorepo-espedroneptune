# HealthCore Operations Backoffice

Internal operations dashboard built with React (JavaScript), Vite, and Tailwind CSS v4. It presents sample billing denial, no-show, and CME reporting; provides a supplier directory backed by the local supplier API; embeds the Talent Pipeline candidate workspace; and offers private aggregate incident CSV analysis at `/incidents`.

## Requirements

- Node.js and npm
- For supplier management, the supplier API should be running at `http://localhost:8000` (or set `VITE_SUPPLIER_API_URL` to its base URL).
- For the Talent Pipeline, the configured candidate REST API must be reachable (defaults to `https://playground.4geeks.com/tracker/api/v1`; override with `VITE_API_BASE_URL`).
- For Incident Analysis, run `python -m uvicorn services.api.main:app --reload` from the repository root. The Vite dev server proxies `/api` to `http://localhost:8000`.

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

The operations dashboard uses synthetic sample records only. Supplier create, list, filtering, rate edits, activation/suspension, and deletion use the supplier API. Talent Pipeline is available from Administration and retains candidate search, filters, profiles, registration/editing, status/stage updates, and notes. Incident Analysis processes uploaded CSV in memory, displays and exports aggregate metrics only, and keeps results in the API process scoped to an HttpOnly session cookie. It does not persist patient-level data. The analyzer accepts files up to 10 MB; use synthetic data during development and testing.