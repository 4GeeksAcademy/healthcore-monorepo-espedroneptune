# Development Rule: HealthCore Monorepo Structure

**Purpose:** Enforce clear ownership and prevent file placement errors. This rule ensures that every new application, service, or feature is added to the correct top-level directory, reducing confusion and maintaining a scalable, understandable codebase.

**Scope:** Always active; applies to all code contributions to the HealthCore repository.

---

## Mandatory Behaviors

All contributors **must** follow these placement rules:

### 1. User-Facing Applications → `uis/`

**What belongs here:**
- Web applications with HTML interfaces
- Dashboards, portals, and admin panels
- Patient-facing websites and mobile-web UIs
- Downloadable desktop or mobile apps that have a visual UI

**Examples:**
- `uis/website/` — Public HealthCore website (English/Spanish, homepage at `/`)
- `uis/backoffice/` — Internal operations dashboard for clinical and admin staff
- `uis/patient-app/` — Patient mobile-web portal (future)

**Structure:**
- Each UI application is a **separate Vite/Next.js/React project** with its own `package.json`
- Entry point is typically `src/main.tsx` or `src/index.tsx`
- Build output goes to `dist/`
- Each app runs independently (may share types via `@repo/shared-types`)

**Prohibited:**
- Do not place UI files at the root or mixed with backend code
- Do not create UI code inside `services/` or `agents/`

---

### 2. Backend APIs & Services → `services/api/`

**What belongs here:**
- FastAPI application and routers
- Background task handlers
- Webhook endpoints
- API schemas and documentation

**Single Centralized API Pattern:**
- One main FastAPI app: `services/api/main.py`
- Domain routers: `services/api/routers/appointments.py`, `services/api/routers/claims.py`, etc.
- Do **not** create microservices or separate backend apps early
- Extract to separate workers only when scaling demands it

**Example Structure:**
```
services/api/
├── main.py                # FastAPI app setup
├── requirements.txt       # Python dependencies
├── routers/
│   ├── appointments.py    # GET/POST /appointments
│   ├── claims.py          # GET /claims, billing logic
│   ├── clinicians.py      # GET /clinicians, CME tracking
│   └── locations.py       # GET /locations
├── models/
│   └── schemas.py         # Pydantic schemas
├── utils/
│   └── database.py        # DB connection, queries
└── Dockerfile             # Container config
```

**Prohibited:**
- Do not create `services/billing-api/`, `services/appointments-api/`, etc.
- Do not place business logic outside `services/api/` unless it's truly shared
- Do not mix frontend and backend code in `services/`

---

### 3. Shared Types & Utilities

**Where to place shared code:**

#### **TypeScript/JavaScript Shared Types**
- Location: `packages/shared/`
- Package name: `@repo/shared-types`
- Contents: TypeScript interfaces, enums, type definitions used across frontend and backend
- Imported as: `import { Appointment } from '@repo/shared-types'`

#### **HealthCore Business Logic & Utilities**
- Location: `src/types.ts` and `src/utils/`
- Contents: HealthCore-specific models (Claim, Appointment, Clinician) and utilities (calculations, filters, validators)
- Used by: Operations dashboard and backend API
- Examples from Milestone 2:
  - `src/types.ts` — Domain interfaces (Claim, Appointment, Clinician, CMERecord)
  - `src/utils/collections.ts` — Search, filter, sort operations
  - `src/utils/billing.ts` — Denial rate calculations
  - `src/utils/noshow.ts` — No-show cost and revenue analysis
  - `src/utils/cme.ts` — CME compliance tracking
  - `src/utils/validation.ts` — Data validation helpers

**Prohibited:**
- Do not place business logic in `shared/` or root; use `src/utils/` for HealthCore-specific logic
- Do not export everything from one place; organize by domain (billing, CME, collections)

---

### 4. AI Agents & Skills

#### **Agents** → `agents/`
- Complete AI agent implementations
- Agent initialization, configuration, tools
- Example: An appointment assistant agent that calls tools to book appointments

#### **Reusable Skills** → `skills/`
- Reusable agent capabilities and workflows
- Skills are templates agents can compose and call
- Each skill includes: objective, inputs, instructions, outputs, acceptance criteria
- Examples:
  - `skills/appointment-booking-workflow/` — Validate and book appointments
  - `skills/billing-analysis/` — Analyze claim denials and suggest actions
  - `skills/cme-audit/` — Audit clinician CME compliance

**Example Skill Structure:**
```
skills/appointment-booking-workflow/
├── SKILL.md               # Objective, inputs, steps, outputs, criteria
├── example-input.json     # Sample input data
├── example-output.json    # Sample output
└── README.md              # Usage instructions
```

**MCP Servers** → `mcps/`
- Model Context Protocol servers that expose APIs and tools
- Used by agents to interact with services, databases, external systems

**Prohibited:**
- Do not place agent code in `services/` or `uis/`
- Do not create agents for one-time tasks; use skills for reusable workflows

---

### 5. Data Processing & Pipelines → `data/`

**What belongs here:**
- Raw data files (CSV, JSON, XML from clinics, insurers)
- Data pipelines and ETL scripts
- Processed datasets (cleaned, normalized)
- Evaluation sets for testing and validation
- Data documentation and schema descriptions

**Example Structure:**
```
data/
├── raw/
│   ├── clinic-locations.csv
│   ├── sample-appointments.json
│   └── sample-claims.csv
├── processed/
│   └── ...
├── pipelines/
│   └── import_claims.py
└── README.md              # Data catalog and descriptions
```

**Prohibited:**
- Do not store sensitive patient data in the repository (use environment-based references)
- Do not version large binary files; use Git LFS or external storage
- Do not mix data scripts with application code

---

### 6. Infrastructure & Deployment → `infra/`

**What belongs here:**
- Docker configuration (`Dockerfile`, `docker-compose.yml`)
- Kubernetes manifests (if applicable)
- Environment configuration files
- Deployment scripts and automation

**Root Level:**
- `docker-compose.yml` orchestrates the full local development stack
- Example: PostgreSQL database, FastAPI backend, Vite frontend on different ports

**Prohibited:**
- Do not scatter Docker configs across multiple folders
- Do not hardcode secrets in Docker files; use environment variables

---

### 7. Operational & Development Scripts → `scripts/`

**What belongs here:**
- Database setup and migration scripts
- Data import and export utilities
- Utility scripts for local development (e.g., reset database, seed sample data)
- CI/CD helper scripts (if not using GitHub Actions)

**Prohibited:**
- Do not place business logic scripts here; use `services/` or `src/utils/`
- Do not execute scripts without clear documentation

---

### 8. Cross-Project Documentation → `docs/`

**What belongs here:**
- Architecture documentation and diagrams
- Decision records (ADRs) for major decisions
- API documentation (not auto-generated)
- Development guide for onboarding
- Multi-project design decisions

**Example:**
```
docs/
├── ARCHITECTURE.md                 # Overall system design
├── ADR/
│   ├── 001-monorepo-structure.md   # Why monorepo?
│   └── 002-centralized-api.md      # Why single FastAPI app?
├── API-DESIGN.md                   # REST conventions, versioning
└── ONBOARDING.md                   # First-time contributor guide
```

**Prohibited:**
- Do not duplicate documentation that exists in directory READMEs
- Do not store code examples here (link to actual implementation)

---

### 9. Internal Tools & Build Config → `internal/`

**What belongs here:**
- Custom CLI tools for development (e.g., code generator, testing utility)
- Build configuration and tooling
- Internal development utilities not shipped with the application

**Prohibited:**
- Do not use this folder for temporary scripts; use `scripts/` instead
- Do not ship internal tools to production

---

### 10. CI/CD & Automation → `workflows/`

**What belongs here:**
- GitHub Actions workflows (`.github/workflows/` → `workflows/` reference)
- n8n or Zapier automation flows
- Scheduled jobs and automation rules

---

## Prohibited Behaviors

All contributors **must not**:

1. **Create nested parallel repositories**
   - ❌ `services/my-backend/` with its own `git` repository
   - ❌ `uis/my-app/` that is a submodule
   - ✅ Each `uis/` app and `services/api/` have one `package.json` or `pyproject.toml`

2. **Dump code in the wrong place**
   - ❌ Frontend code in `services/` or root
   - ❌ Backend code in `uis/` or root
   - ❌ Business logic mixed with infrastructure
   - ✅ Clear separation by responsibility

3. **Hardcode secrets or sensitive data**
   - ❌ API keys in source files
   - ❌ Database passwords in `docker-compose.yml`
   - ❌ Patient PII in test data committed to repo
   - ✅ Use environment variables and `.env` files (never commit `.env`)

4. **Skip type safety**
   - ❌ TypeScript without strict mode enabled
   - ❌ Python functions without type hints
   - ✅ All new code has type annotations

5. **Modify protected files without approval**
   - ❌ Changing `memory-bank/` structure without documenting decisions
   - ❌ Modifying `AGENTS.md` without CTO review
   - ❌ Changing `.agent/rules/` without approval
   - ✅ Request approval before modifying protected files

---

## Company-Specific Requirements

This rule reflects HealthCore's business needs:

### Multi-Country Operations
- Support US regulations (Texas, Florida, Georgia) and UK regulations (London, Manchester)
- APIs must handle different insurance payers and billing requirements
- Appointment system must respect clinic hours across time zones

### Business Logic Areas
- **Billing & Denials**: Track claim denials by payer and location (Tom Callahan's team)
- **No-show Analysis**: Estimate revenue impact per clinic per week (Marcus Reid's team)
- **CME Compliance**: Track and alert on clinician education requirements (Diane Foster's team)
- **Appointment Management**: Core feature of AI appointment assistant (future)

### CTO Principle
> "The goal of this milestone is not complexity — it's reliability. These numbers go to Tom, Marcus, and Diane every Monday morning. If they're wrong, I hear about it. Write code you can trust." — James Osei, CTO

- Prioritize correctness over architectural elegance
- Keep the API centralized and maintainable
- Use clear, verifiable business logic
- Document decisions in the memory bank

---

## Validation

Before committing code, verify:

✓ New files are in the correct top-level directory per this rule
✓ No nested parallel repositories or duplicate package managers
✓ No secrets hardcoded
✓ All code has type annotations
✓ Protected files were only modified with approval

---

**Last Updated:** 2026-12-08  
**Rule Version:** 1.0
