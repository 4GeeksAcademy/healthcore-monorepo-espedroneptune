# HealthCore Talent Pipeline Tracker

A React application for HealthCore's People & Talent team to manage recruitment candidates through the pipeline.

## Features

- Fetch candidates from the configured REST API; search by name/email and filter by status/stage.
- View candidate profiles and application details.
- Register candidates and edit existing profiles, with client-side validation and operation feedback.
- Update candidate status and recruitment stage.
- List, add, and delete candidate notes.
- Loading, empty, success, and retryable error states.
- Query-string-backed filters with browser back/forward navigation.

## Stack

- React 19 + JavaScript (ES modules)
- Vite 6
- Tailwind CSS 4 (Vite plugin and CSS entry), with bespoke CSS for the tracker UI
- Native Fetch API

## Requirements and setup

Node.js 20.19+ or 22.12+ and npm are recommended for Vite 6.

```sh
cd uis/talent-pipeline-tracker
npm install
cp .env.example .env.local
npm run dev
```

The dev server listens on `http://localhost:5173` and `0.0.0.0` for forwarded development environments. Set the API endpoint in `.env.local` using Vite's `VITE_` prefix:

```dotenv
VITE_API_BASE_URL=https://playground.4geeks.com/tracker/api/v1
```

Vite exposes client-side environment values in the generated bundle. Do not put secrets in `VITE_` variables.

## Build and preview

```sh
npm run build
npm run preview
```

## Routes and API

- `/` — candidate list and search/filter controls. `search`, `status`, and `stage` are URL query parameters.
- `/candidates/new` — candidate registration.
- `/candidates/:id` — candidate details, editing, status/stage controls, and notes.

The API defaults to `https://playground.4geeks.com/tracker/api/v1`. It uses `/records` for candidate list/create, `/records/:id` for details/update/status or stage changes, and `/records/:id/notes` for note operations. The service layer handles API errors and HTTP 204 responses.

## Project structure

```text
talent-pipeline-tracker/
├── index.html
├── vite.config.js
├── src/
│   ├── main.jsx
│   ├── styles.css
│   ├── components/   # Candidate pages, forms, filters, profile, notes, and states
│   └── services/     # Fetch API and display utilities
├── .env.example
└── package.json
```

## Manual verification checklist

- Candidate fetching, query-backed search/status/stage filters, clear filters, and browser back/forward.
- Candidate detail and retryable API errors.
- Required form validation, optional URL validation, create and edit flows.
- Status/stage updates and error feedback.
- Notes fetch, add, empty state, delete confirmation, and request failures.
- Responsive layout and keyboard/focus behavior in a browser.
