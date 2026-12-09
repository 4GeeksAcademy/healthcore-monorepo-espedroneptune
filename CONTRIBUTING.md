# Contributing to HealthCore Monorepo

Thank you for helping improve the HealthCore platform!

## Quick Start

1. **Fork & Clone**
   ```bash
   git clone https://github.com/4GeeksAcademy/healthcore-monorepo-espedroneptune.git
   cd healthcore-monorepo-espedroneptune
   ```

2. **Create Feature Branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make Changes**
   - Write code following project conventions
   - Add tests for new functionality
   - Update documentation as needed

4. **Test Locally**
   ```bash
   # Run tests
   npm test          # For frontend
   pytest           # For backend
   ```

5. **Commit & Push**
   ```bash
   git commit -m "feat: add your feature"
   git push origin feature/your-feature-name
   ```

6. **Open Pull Request**
   - Describe what changes you made and why
   - Reference related issues
   - Wait for review

## Code Standards

### TypeScript/JavaScript
- Use TypeScript for type safety
- Follow ESLint configuration
- Format with Prettier

### Python
- Use Python 3.9+
- Format with Black
- Lint with Pylint
- Type hints required

### Git Workflow
- Keep commits small and focused
- Use conventional commit messages
- Rebase before merging
- One feature per branch

## Testing

All code must include tests:
- Unit tests for all functions/methods
- Integration tests for APIs
- E2E tests for user workflows

Minimum coverage: **70%**

## Documentation

Update documentation for:
- API endpoints (docstrings)
- Complex algorithms (inline comments)
- New features (README updates)
- Architecture changes (docs/)

## Merge Requirements

✅ Required to merge:
- All tests passing
- Code review approved
- No merge conflicts
- Coverage ≥ 70%
- All CI checks green

## Getting Help

- Check [memory-bank/lessons/](./memory-bank/lessons/) for examples
- Read [GOVERNANCE.md](./GOVERNANCE.md) for standards
- Open an issue for questions

---

**Code of Conduct**: Be respectful, collaborative, and constructive.
