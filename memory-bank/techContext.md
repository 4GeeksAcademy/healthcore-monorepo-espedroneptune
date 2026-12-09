# Technical Context — HealthCore

## Technology Stack

### Frontend (UI Layer)

- **Framework**: Vite + React/TypeScript (or Vanilla JS with Vite)
- **Styling**: Tailwind CSS
- **Deployment**: GitHub Pages (public website) + internal hosting (backoffice)
- **State Management**: React hooks or similar lightweight patterns
- **Testing**: Playwright for E2E browser testing

**Monorepo Structure:**
- `uis/website/`: Public corporate website (homepage at `/`)
- `uis/backoffice/`: Internal operations dashboard (entry at `/`)
- Both are separate Vite applications with independent package management

### Backend (API & Services)

- **Framework**: FastAPI (Python 3.10+)
- **Pattern**: Centralized single API app (`services/api/`) with routers per domain
- **Database**: PostgreSQL (expected for persistent data; not yet configured)
- **Async Runtime**: Python `asyncio`
- **Testing**: pytest + pytest-asyncio
- **API Documentation**: Auto-generated OpenAPI/Swagger via FastAPI

**Monorepo Structure:**
- `services/api/`: Main FastAPI application
  - Routers for domains: `/locations`, `/appointments`, `/claims`, `/clinicians`
  - Background task handlers
  - Webhook endpoints

### Shared Utilities & Types

- **Package**: `@repo/shared-types` in `packages/shared/`
- **TypeScript Models**: `src/types.ts` and `src/utils/` (Milestone 2 implementation)
  - Collections utilities (search, filter, sort)
  - Claim and denial rate calculations
  - No-show cost and revenue analysis
  - CME compliance tracking
  - Date and validation helpers

### AI & Agents

- **Framework**: LLM agents with tool integration (Claude, OpenAI, or similar)
- **Tools**: Model Context Protocol (MCP) servers in `mcps/`
- **Agent Skills**: Reusable agent capabilities in `skills/`
- **Storage**: Agent state/context in memory or persistent backends (TBD)

**Monorepo Structure:**
- `agents/`: AI agent templates and implementations
- `skills/`: Reusable agent capabilities and workflows
- `mcps/`: MCP servers exposing tools for agents

### Infrastructure & Deployment

- **Containerization**: Docker + docker-compose
- **Orchestration**: Local docker-compose for development; production TBD
- **CI/CD**: GitHub Actions workflows in `workflows/`
- **Configuration**: Environment files per environment (dev, staging, prod)
- **Scripts**: Operational scripts in `scripts/`

### Data Pipelines & Processing

- **Data Location**: `data/` folder for raw, processed, and evaluated datasets
- **Processing**: Python scripts or background workers for ETL/transformations
- **Formats**: CSV, JSON, Parquet (as needed per pipeline)

## Architecture Decisions

### Monorepo vs. Polyrepo

**Decision: Monorepo with single responsibility per top-level folder**

- **Rationale**: HealthCore Digital operates as a single cross-functional team. A monorepo enables:
  - Shared types and contracts (`@repo/shared-types`)
  - Coordinated releases across frontend, backend, and AI components
  - Easier onboarding for new team members
  - Simplified local development with docker-compose

- **Constraint**: Each top-level folder has a single responsibility (not nested repos).

### Centralized API vs. Microservices

**Decision: Single centralized FastAPI app with domain routers**

- **Rationale** (from CTO James Osei):
  - Avoid premature complexity
  - Easier debugging and maintenance
  - Single entry point for clients
  - Extract microservices only when scaling demands it

- **Pattern**: `services/api/` contains routers for `/locations`, `/appointments`, `/claims`, `/clinicians`, etc.

### Frontend Applications

**Decision: Separate Vite applications for distinct user experiences**

- **Public Website** (`uis/website/`):
  - Patient and visitor-facing corporate information
  - Appointment booking interface (later integrated with AI assistant)
  - Bilingual English/Spanish support
  - Entry point: homepage at `/`

- **Operations Dashboard** (`uis/backoffice/`):
  - Internal admin and clinical staff only
  - Metrics for billing, no-shows, CME compliance
  - Separate entry point at `/` (runs on different port/domain)
  - Consumes TypeScript utilities from `src/utils/`

### AI & Agent Strategy

- **Agents**: Coordinate workflows, call tools, process business logic
- **Skills**: Reusable, documented workflows for common tasks
- **MCP Servers**: Expose APIs and databases as tools for agents
- **State**: Store agent context and conversation history in persistent backends

## Development Environment

### Local Setup

1. **Node.js**: v18+ (for Vite frontends)
2. **Python**: 3.10+ (for FastAPI backend)
3. **Docker**: Local docker-compose orchestration for databases and services
4. **Git**: Branch-based development with GitHub PRs for review

### Codespaces

- Pre-configured with the monorepo structure
- Node.js and Python already available
- Port forwarding for `localhost:5173` (Vite), `localhost:8000` (FastAPI)
- Persistent development branch per team member

### Database (Planned)

- **Primary**: PostgreSQL for transactional data (appointments, claims, clinicians)
- **Configuration**: Via `docker-compose.yml` at repository root
- **Migrations**: Alembic for schema management (TBD)
- **Seeding**: Sample data for HealthCore clinics, clinicians, and appointments

## Key Development Constraints

### Data & Privacy

- **No hardcoded secrets**: Use environment variables or secrets management
- **No sensitive data in memory bank**: Summarize safely; never commit PII
- **Multi-country compliance**: Support US and UK regulatory requirements
- **Audit trails**: Backend logs appointment, claim, and CME changes for compliance

### Code Quality & Testing

- **TypeScript**: Strict mode for frontend and shared utilities
- **Python**: Type hints required; mypy for static analysis
- **Testing**: Unit tests for utilities, E2E for frontends, integration tests for API
- **Linting**: ESLint (JS/TS), black + isort (Python)
- **Code Review**: All PRs require review; protected main branch

### File Modification Rules

**Protected Files** (require approval before modification):
- `memory-bank/`: Only update with verified, dated entries (see `.agent/memory-bank-rules.md`)
- `AGENTS.md`: Documents agent contract; changes affect all future agent sessions
- `.agent/rules/`: Development rules and constraints
- Root `README.md`: Updates to folder structure should sync with `memory-bank/project-structure.md`

**Public Files** (can be modified during implementation):
- `uis/website/` and `uis/backoffice/`: Frontend source code
- `services/api/`: Backend implementation
- `src/utils/`: Business logic and utilities
- Application-specific README files

## Deployment & Production

### Website Hosting

- **Static export**: Built via `npm run build` → `/dist/index.html` and `/application.html`
- **Target**: GitHub Pages or similar CDN (not yet configured)
- **Environment**: Public URLs for patient access

### API Hosting

- **Container**: Docker image built from `services/api/Dockerfile` (TBD)
- **Target**: Cloud platform (AWS, Vercel, Render) or on-premises VPS (TBD)
- **Environment**: Production `.env` with database URL, API keys, feature flags

### Database Hosting

- **Local Dev**: docker-compose PostgreSQL instance
- **Production**: Managed PostgreSQL (AWS RDS, Supabase, etc.) — TBD

## Documentation & Knowledge Base

### In-Repository

- Root `README.md`: Monorepo orientation
- Directory-level `README.md` files: Guidance for each area (e.g., `uis/README.md`, `services/README.md`)
- `docs/`: Cross-project architecture and decision records (ADRs)
- Inline code comments: Clarifications for complex business logic only

### Memory Bank (This Directory)

- `projectBrief.md`: Business context and company overview
- `techContext.md`: Technology stack and architectural decisions (this file)
- `progress.md`: Dated log of verified implementation milestones
- `project-structure.md`: Navigational index for finding code ownership
- `lessons/`: Reusable implementation lessons and references

## Next Steps

1. **Backend Setup**: Initialize FastAPI project structure in `services/api/`
2. **Database Schema**: Define entities for appointments, claims, clinicians, CME records
3. **API Endpoints**: Implement REST endpoints for CRUD and business logic
4. **Frontend Integration**: Connect backoffice dashboard to API endpoints
5. **Testing Infrastructure**: Set up pytest, Playwright, and CI/CD validation
6. **Deployment**: Configure GitHub Actions for build, test, and deploy steps
