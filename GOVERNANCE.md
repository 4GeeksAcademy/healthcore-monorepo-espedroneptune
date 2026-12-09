# HealthCore Monorepo Governance & Standards

## 1. Repository Structure

```
healthcore-monorepo-espedroneptune/
├── .agent/              # Copilot agent infrastructure
│   ├── rules/          # Agent rules and instructions
│   └── skills/         # Reusable skills and workflows
├── services/           # Backend services
│   └── healthcore_api/ # Modular FastAPI application
├── uis/                # User Interface Applications
│   └── backoffice/              # Operations dashboard, including Talent Pipeline
├── docs/               # Architecture & design docs
├── memory-bank/        # Project memory, decisions, lessons
└── tests/              # Shared test utilities
```

## 2. Code Quality Standards

### Commit Messages
- Use conventional commits: `type: description`
- Types: feat, fix, docs, style, refactor, test, chore
- Example: `feat: add candidate filtering to pipeline tracker`

### Branch Naming
- Features: `feature/feature-name`
- Fixes: `fix/issue-name`
- Always use lowercase with hyphens

### Code Review
- All PRs require review before merge
- CODEOWNERS file defines responsible reviewers
- Automated checks must pass (CI/CD, linting, tests)

## 3. Development Workflow

### Starting New Work
1. Create feature branch from `main`
2. Make focused commits with clear messages
3. Push and open pull request
4. Wait for reviews and CI to pass
5. Merge when approved

### Testing Requirements
- Unit tests for all services
- Integration tests for APIs
- E2E tests for UIs
- Minimum 70% code coverage

## 4. Documentation Requirements

- README.md in each service/UI directory
- QUICKSTART.md for onboarding
- Architecture docs in /docs
- Decisions logged in memory-bank/

## 5. CI/CD Standards

- Automated testing on all PRs
- Linting and formatting checks
- Security scanning
- Automated deployment to staging on merge to main

## 6. Release Management

- Semantic versioning (MAJOR.MINOR.PATCH)
- Release notes required for each version
- Tagged commits for releases
- Changelog maintained in CHANGELOG.md

## 7. Security

- No secrets in repository
- Use environment variables for credentials
- Credentials in .env files (never committed)
- Regular dependency updates
- Security audits quarterly

## 8. Maintenance

- Keep main branch production-ready
- Delete merged branches
- Archive stale branches after 90 days
- Monthly dependency updates
- Quarterly security reviews

---

**Last Updated**: 2026-12-09  
**Maintained by**: @Espedro  
**Status**: Active
