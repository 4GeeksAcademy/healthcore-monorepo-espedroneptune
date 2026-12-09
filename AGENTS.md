# Agent Guidance — HealthCore

This document defines how agents operate within the HealthCore repository and the infrastructure they depend on.

## Before Every Session: Read the Memory Bank

Agents must read the following before starting implementation work:

1. **[`memory-bank/projectBrief.md`](./memory-bank/projectBrief.md)** — Company overview, departments, appointment assistant vision, and project objectives
2. **[`memory-bank/techContext.md`](./memory-bank/techContext.md)** — Technology stack, architecture decisions, development constraints
3. **[`memory-bank/progress.md`](./memory-bank/progress.md)** — Current project status, completed milestones, decisions, and next steps
4. **[`memory-bank/project-structure.md`](./memory-bank/project-structure.md)** — Navigational index to find code ownership and relevant areas

Then, based on the task at hand, read the relevant directory README (e.g., `uis/README.md` before modifying frontend code).

## Mandatory Pre-Commit Workflow

Before submitting code for review (via pull request), agents must complete these **four ordered steps**:

### Step 1: Run Static Analysis & Linting

```bash
# TypeScript/JavaScript
npm run lint        # ESLint for JS/TS files
npm run typecheck   # TypeScript strict-mode check

# Python
black .             # Code formatting
isort .             # Import sorting
mypy src/           # Type checking
```

**Acceptance:** No errors reported; code is formatted consistently.

### Step 2: Run Tests (Existing or New)

```bash
# Frontend
npm run test        # Unit and component tests
npm test -- --coverage  # Optional: coverage report

# Backend
pytest              # Run all backend tests
pytest --cov        # Optional: coverage report
```

**Acceptance:** All tests pass; new code has unit tests (at minimum for business logic).

### Step 3: Validate Git Diff & Memory Bank Updates

```bash
# Check for trailing whitespace, DOS line endings, large files
git diff --check

# Verify memory bank changes
# If you modified code in memory-bank/, ensure:
# - Your entry is dated (YYYY-MM-DD format)
# - Your entry summarizes scope, verification, decisions, and next steps
# - You did NOT delete or rewrite historical entries
```

**Acceptance:** No whitespace issues; memory bank entry is concise and truthful.

### Step 4: Document & Create Pull Request

```bash
# Commit with descriptive message
git add .
git commit -m "Brief title

Longer description of what changed, why, and any decisions made.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"

# Push to your branch
git push origin <your-branch>

# Create or update PR on GitHub
# PR title: Brief, action-oriented (e.g., 'Implement appointment booking API')
# PR description:
#   - What problem does this solve?
#   - What files changed?
#   - How was it tested?
#   - Any blockers or follow-up work?
```

**Acceptance:** PR exists, targets the correct base branch, and includes a summary of changes.

## Protected Files

The following files **require explicit developer approval** before modification:

| File or Directory | Reason | Who Approves |
| --- | --- | --- |
| `memory-bank/` | Preserves verified history and project context | CTO or project lead |
| `AGENTS.md` | Defines agent contract; affects all future sessions | CTO or project lead |
| `.agent/rules/` | Development standards and constraints | CTO or project lead |
| `.agent/memory-bank-rules.md` | Rules for maintaining memory bank | CTO or project lead |
| Root `README.md` | Monorepo orientation; must sync with `memory-bank/project-structure.md` | CTO or project lead |
| `docker-compose.yml` | Infrastructure and local dev environment | CTO or DevOps lead |

**Exception:** When implementing assigned work in an application area (e.g., `uis/website/`, `services/api/`), you may modify files in that area freely as long as you follow the development rules in `.agent/rules/`.

## Validation & Documentation Requirements

### Code Quality

1. **TypeScript/JavaScript**
   - Strict type checking enabled
   - ESLint passes with no warnings
   - No `any` types unless documented with a reason

2. **Python**
   - Type hints on all function signatures
   - mypy passes with no errors
   - Black formatting applied; imports sorted with isort

3. **Testing**
   - Unit tests for business logic (utilities, calculations, validations)
   - Integration tests for API endpoints
   - E2E tests for critical user workflows (optional for Milestone 1)
   - New code has at least 70% unit test coverage

### Documentation

1. **Code Comments**
   - Explain *why*, not *what*
   - Comment only on complex logic or non-obvious decisions
   - Avoid redundant comments on simple assignments or property access

2. **Memory Bank Updates**
   - Add a dated entry to `memory-bank/progress.md` after completing meaningful work
   - Record scope, files affected, verification checks run, decisions made, and next steps
   - Distinguish verified facts from assumptions
   - Never commit sensitive data (PII, secrets, API keys)

3. **README Files**
   - Update relevant directory README (e.g., `uis/README.md`) when adding a new application
   - Include setup instructions, build commands, and testing guidance
   - Link to relevant memory bank entries for context

## Development Rules & Constraints

Agents must follow the development rules in [`.agent/rules/`](./.agent/rules/). Key rules include:

### Monorepo Structure

- **User-facing applications** (websites, dashboards, portals) → `uis/`
- **Backend APIs and services** → `services/api/` (single centralized FastAPI app with domain routers)
- **Shared types and utilities** → `packages/shared/` or `src/types.ts` / `src/utils/`
- **Business logic utilities** (HealthCore-specific calculations, models) → `src/utils/`
- **AI agents and workflows** → `agents/` for agents; `skills/` for reusable capabilities
- **Data processing** → `data/` for raw, processed, and evaluated datasets
- **Infrastructure** → `infra/` for Docker, deploy configs; `scripts/` for operational scripts

### Prohibited Behaviors

- Do not create nested parallel repositories (avoid subdirectories with their own `package.json` or `pyproject.toml` outside the established structure)
- Do not dump frontend code in root or backend services alongside frontend
- Do not hardcode secrets, API keys, or sensitive data
- Do not skip TypeScript strict mode or Python type checking
- Do not modify protected files without approval (see Protected Files section above)

### Company-Specific Requirements

- Support multi-country constraints (US: Texas, Florida, Georgia; UK: London, Manchester)
- Include business logic for appointment assistant, billing denials, no-show analysis, CME compliance
- Use real sample data from HealthCore's briefing (12 clinics, 600 visits/week, insurance integration)
- Follow CTO James Osei's principle: "Reliability over complexity"

## How Agents Discover and Apply Rules

1. **On First Run**: Agent reads this `AGENTS.md` file and links to `memory-bank/` files
2. **For New Features**: Agent checks `.agent/rules/` for relevant development rules (e.g., folder structure, naming conventions)
3. **For Recurring Tasks**: Agent checks `.agent/skills/` for reusable workflows and templates
4. **Before Committing**: Agent runs the four-step pre-commit workflow (linting, tests, diff check, PR)
5. **For Context**: Agent reads directory-level `README.md` files in the relevant project area

## Skill Discovery

Reusable agent skills are stored in [`.agent/skills/`](./.agent/skills/). Each skill includes:

- **Objective**: What problem does this skill solve?
- **Inputs**: Data and parameters required
- **Step-by-step Instructions**: Detailed workflow steps
- **Expected Outputs**: What the skill produces
- **Acceptance Criteria**: Verifiable checks that the skill succeeded

Skills are organized by domain (e.g., appointment management, billing, CME compliance) and include examples or sample data.

**Current Skills:**
- [`.agent/skills/appointment-booking-workflow/`](./.agent/skills/appointment-booking-workflow/) — Workflow for validating and booking patient appointments

## Code Review & Approval Process

1. **Self-Review**: Before creating a PR, agent reviews own code against linting and testing requirements
2. **Automated Checks**: GitHub Actions runs CI/CD (lint, test, build)
3. **Peer Review**: One or more team members review code for correctness, clarity, and compliance with business logic
4. **Approval & Merge**: PR requires at least one approval before merging to main

## Questions?

If a rule is unclear or conflicts with business logic, check the memory bank first, then ask for clarification in the PR thread or team chat. Document the decision in the memory bank once resolved.

---

**Last Updated:** 2026-12-08
**Version:** 1.0