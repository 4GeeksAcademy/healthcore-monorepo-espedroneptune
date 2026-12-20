# HealthCore Testing Plan and Results

## Objectives

- Verify existing authentication behavior at the HTTP, service, and persistence boundaries without adding application features.
- Protect the Incident Manager and Supplier Manager API contracts with isolated endpoint tests.
- Exercise existing frontend utility behavior with a lightweight Jest suite.
- Keep tests deterministic and isolated from production data, live email, and external services.

## Verified stack and setup

The repository uses Python 3.12, FastAPI, Pydantic 2, TinyDB, bcrypt, python-jose, React, and Vite. It does not use Next.js. Python dependencies are declared in root `pyproject.toml` and locked in `uv.lock`; the two frontend Vite apps have independent `package.json` manifests. The Codespace initially did not provide uv, Node.js, or npm. uv was installed locally in the user environment; no system-wide package installation or Codespace rebuild was performed.

The root project uses Flit metadata but is a monorepo rather than an installable `healthcore_monorepo` Python module. `uv run` originally attempted and failed an editable Flit build. Root `pyproject.toml` now configures `[tool.uv] package = false`, allowing `uv run` to execute without packaging the repository. pytest-cov is included in the existing `test` extra and locked in `uv.lock`.

```bash
uv sync --extra test --extra data-analysis
uv run pytest --collect-only
uv run pytest
uv run pytest --cov --cov-report=term-missing
uv run pytest --cov=services.healthcore_api.routers.auth --cov=services.healthcore_api.services.auth --cov=services.healthcore_api.database.auth --cov=services.healthcore_api.routers.incidents --cov=services.healthcore_api.routers.suppliers --cov-report=term-missing services/healthcore_api/tests/test_auth.py services/healthcore_api/tests/test_incidents.py services/healthcore_api/tests/test_suppliers.py
```

Root pytest discovery is explicitly scoped to the existing `services` tests and
`skills/data-analysis/scripts` CLI tests in `[tool.pytest.ini_options]`. The
second directory contains two synthetic-file tests and uses
`pytest.importorskip('pandas')`; it is reported as skipped when pandas is
unavailable. A previous zero-collection invocation was caused by running pytest
from `uis/backoffice`, not by uv or missing test files. pandas is available as
the dedicated optional `data-analysis` extra; installing the setup command
above enables both CLI tests. With pandas available, root collection reports
75 tests (73 service tests and 2 pandas CLI tests).

Backoffice Jest tests use `ts-jest` to exercise the shared TypeScript utilities from the monorepo root:

```bash
cd uis/backoffice
npm install
npm run test:coverage
npm run build
npm audit
```

The website has a separate dependency manifest and build:

```bash
cd uis/website
npm install
npm run build
```

## Authentication endpoints and existing coverage

Authentication routes are defined in `services/healthcore_api/routers/auth.py`; user and profile routes are in `routers/users.py` and `routers/profiles.py`. Existing tests are in `services/healthcore_api/tests/test_auth.py`.

| Endpoint / behavior | Existing scenarios verified | Important because |
| --- | --- | --- |
| `POST /users` registration | Persists user and associated profile; password hashed; default role; forbidden role, duplicate email, malformed email/password, failed profile insertion cleans up user | Prevents plaintext credential storage, duplicate accounts, and orphaned partial registrations |
| `POST /auth/login` | JSON and OAuth2 form success, token subject/expiration, malformed JSON, incorrect credentials, inactive account, empty credentials | Confirms accepted login formats and rejects invalid or disabled accounts |
| JWT-protected routes | Missing, malformed, expired, unknown-user, and inactive-user access token rejected; authenticated identity and profile returned | Protects user data and ties profile access to authenticated identity |
| User/profile routes | Profile update, cross-user authorization denial, credential updates, role restrictions, delete cleanup, admin role update and duplicate-email rejection | Protects ownership boundaries and persistence integrity |
| `POST /auth/forgot-password` | Generic response for known/unknown user; invalid email rejected; delivery is mocked; delivery failure invalidates token and logs no recipient or token | Reduces account enumeration and limits sensitive reset data exposure |
| `POST /auth/reset-password` | Successful reset changes usable credentials, token is consumed/persisted, next request invalidates previous token, unknown/expired/access-token misuse rejected, exact expiration boundary rejected, oversized UTF-8 password rejected without consuming token | Ensures reset links are scoped, persisted, and single-use |
| `POST /auth/change-password` | Unauthorized and incorrect-current-password rejection; successful password replacement and reset-token revocation | Ensures only a verified owner changes credentials and stale links do not remain valid |
| Authentication utilities | Hashing and verification are exercised through registration/login/password changes; malformed hashes and over-limit passwords are tested; bad-signature JWT rejected | Checks actual credential/token behavior instead of response serialization alone |

### AI-assisted review and added cases

Reviewing reset-token persistence identified a boundary case now covered: a token whose stored `expires_at` equals the current Unix timestamp is rejected (`expires_at <= now`). Added cases also verify invalid access-token signatures, empty credentials, invalid forgot-password email, malformed password hashes, UTF-8 bcrypt byte overflow, missing profiles, and reset-password byte limits. These tests pin existing behavior; no endpoint or policy was added.

### Endpoint matrix review

The suite was reviewed against each existing authentication/account route in
`routers/auth.py`, `routers/users.py`, and `routers/profiles.py`. Every route
has a successful path and at least one negative/failure path; representative
edge coverage is noted below. Many routes are exercised together in scenario
tests rather than having a dedicated test per route.

| Endpoint / method | Happy-path test(s) | Edge test(s) | Failure test(s) |
| --- | --- | --- | --- |
| `POST /users` | `test_registration_hashes_password_defaults_role_and_creates_profile` | `test_registration_removes_user_when_profile_insertion_fails` | `test_registration_rejects_role_and_duplicate_email`; `test_invalid_email_and_password_payloads_rejected` |
| `GET /users` | `test_user_list_and_owner_read_validate_success_edge_and_missing_records` | Same test asserts response excludes password hashes | `test_missing_malformed_expired_and_inactive_tokens_return_401`; `test_access_token_with_invalid_signature_is_rejected` |
| `GET /users/{user_id}` | `test_user_list_and_owner_read_validate_success_edge_and_missing_records` | Same test covers malformed ID and admin missing-ID 404 | `test_profile_read_update_and_cross_user_restrictions`; `test_missing_malformed_expired_and_inactive_tokens_return_401` |
| `PUT /users/{user_id}` | `test_owner_can_update_credentials_but_not_promote_and_deletion_removes_profile`; `test_admin_can_modify_role_and_duplicate_email_is_rejected` | `test_user_list_and_owner_read_validate_success_edge_and_missing_records` checks malformed password and verifies old credential remains usable | `test_profile_read_update_and_cross_user_restrictions` (non-owner/role 403); `test_admin_can_modify_role_and_duplicate_email_is_rejected`; missing ID 404 in `test_user_list_and_owner_read_validate_success_edge_and_missing_records` |
| `DELETE /users/{user_id}` | `test_owner_can_update_credentials_but_not_promote_and_deletion_removes_profile` verifies user and profile cleanup | `test_admin_deleting_nonexistent_user_returns_not_found_without_side_effects` verifies existing account/profile remain | `test_profile_read_update_and_cross_user_restrictions` (non-owner 403) |
| `POST /auth/login` | `test_login_token_and_authenticated_account`; `test_oauth2_form_login_works_for_swagger` | `test_login_rejects_empty_credentials` (parameterized) | `test_login_malformed_json_returns_validation_error`; `test_bad_credentials_and_inactive_account_rejected` |
| `POST /auth/forgot-password` | `test_forgot_password_is_generic_and_delivers_only_for_active_registered_account` | `test_forgot_password_rate_limit_stops_additional_email_and_token_side_effects` (six calls: only five sends/tokens); `test_new_recovery_request_invalidates_the_previous_token` | `test_forgot_password_rejects_invalid_email_without_creating_token`; `test_password_email_failure_logs_no_recipient_or_reset_token`; generic response for unknown user in `test_forgot_password_is_generic_and_delivers_only_for_active_registered_account` |
| `POST /auth/reset-password` | `test_reset_password_consumes_token_once_and_persists_used_state` | `test_reset_token_at_expiration_boundary_is_rejected`; `test_reset_password_rejects_password_over_bcrypt_byte_limit` | `test_expired_or_unknown_reset_token_rejected`; `test_reset_token_cannot_authenticate_and_access_token_cannot_reset`; replay failure in `test_reset_password_consumes_token_once_and_persists_used_state` |
| `POST /auth/change-password` | `test_change_password_requires_auth_and_current_password_and_revokes_reset_tokens` | Same test verifies reset tokens are revoked | Same test covers missing auth and incorrect current password |
| `GET /auth/me` | `test_login_token_and_authenticated_account` | `test_profiles_report_missing_profile_without_cross_user_fallback` | `test_missing_malformed_expired_and_inactive_tokens_return_401`; `test_access_token_with_invalid_signature_is_rejected` |
| `GET /profiles/me` | `test_profile_read_update_and_cross_user_restrictions` | `test_profiles_report_missing_profile_without_cross_user_fallback` | Missing/invalid-token cases in `test_missing_malformed_expired_and_inactive_tokens_return_401`; `test_profiles_report_missing_profile_without_cross_user_fallback` |
| `PUT /profiles/me` | `test_profile_read_update_and_cross_user_restrictions` | `test_profile_update_rejects_oversized_field_without_changing_saved_profile` | Same test covers unauthorized/missing-profile handling; oversized payload test asserts persisted profile is unchanged |

The previously identified gaps are now covered by focused assertions:
rate-limit exhaustion verifies only five emails and five reset-token rows are
created after six requests (the application invalidates older tokens, leaving
one unused); admin deletion of a nonexistent user preserves the remaining
account/profile; oversized profile input is rejected without changing stored
data. User listing, owner read, malformed ID/password update, and missing-record
lookups also assert returned data and persistence behavior. The user lookup
test uses an admin to distinguish a missing-record 404 from the non-admin
authorization-first 403 behavior for an out-of-scope ID.

## Incident Manager and Supplier Manager

The selected endpoint groups are `/api/incidents` in `services/healthcore_api/routers/incidents.py` and `/api/v1/suppliers` in `routers/suppliers.py`. Existing endpoint integration tests are `tests/test_incidents.py` and `tests/test_suppliers.py`.

| Group | Existing coverage areas | Why it matters |
| --- | --- | --- |
| Incident Manager | Authentication, creation/retrieval, summary aggregation, category/status/origin/branch/date filters, input validation, missing incidents, permitted/forbidden status transitions, resolution timing, country summary | Protects incident lifecycle rules and operational metrics |
| Supplier Manager | Authenticated CRUD, country/category filter combinations, invalid supplier payloads/email/date, missing records, rate/status changes, deletion, unauthorized access | Protects supplier data quality and endpoint lifecycle |

Representative test-function mapping for these endpoint groups:

| Endpoint group / scenario | Test functions in the endpoint test modules |
| --- | --- |
| Incident create/read/filter/summary/status | `test_incident_endpoints_auth_create_filter_summary_and_status`; `test_incident_retrieval_and_each_filter_are_applied` |
| Incident invalid payloads, status edges, missing records | `test_incident_validation_contract_and_safe_error_messages`; `test_status_transitions_and_missing_detail`; `test_incident_missing_and_invalid_category_failures` |
| Supplier CRUD/filter and missing record | `test_supplier_crud_and_filtering`; `test_supplier_list_filters_by_country_and_category`; `test_missing_supplier_returns_404` |
| Supplier invalid payload/auth/missing update | `test_invalid_supplier_payloads_are_rejected` (parameterized); `test_supplier_unauthorized_and_missing_update_endpoints` |

## FE-019 utility function coverage

The Jest suite is `uis/backoffice/tests/utilities.test.js`; it contains 12 tests
and exercises more than three distinct existing utility functions:

| Function | Source file | Happy behavior | Failure / edge behavior |
| --- | --- | --- | --- |
| `filterClaims` | `src/utils/collections.ts` | Matching status returns expected claim | Unmatched location returns empty array; verifies source input is not mutated |
| `findClaimById` | `src/utils/search.ts` | Exact identifier returns matching claim | Missing identifier returns `null` |
| `calculateDenialRate` | `src/utils/transformations.ts` | Mixed paid/denied synthetic claims return 50% | Empty input throws documented error |
| `validateClaim` | `src/utils/validations.ts` | Well-formed synthetic claim returns `{valid: true, errors: []}` | Invalid amount/date/location/patient ID/reason yields validation errors |

Additional tested utilities include binary search, clinician lookup, appointment
filter/sort, claim grouping, no-show calculation, payer/location summaries,
CME status, licence windows, and clinician validation. Inputs are deterministic
synthetic objects; no API or browser calls are made.

Tests use synthetic fixtures only; the historical `incidents-healthcore.csv` is not read or verified. Supplier and incident APIs require bearer authentication. Test additions will use the current rules without relaxing authorization or lifecycle behavior.

## Isolation and external services

- Python API tests use pytest `tmp_path` TinyDB files and FastAPI dependency overrides; fixtures close their database handles and clear overrides.
- Authentication settings are provided via test-only environment variables and reset through `get_settings.cache_clear()`.
- Password-reset delivery is replaced with a local mock; no real email is sent. Error logging assertions ensure addresses and reset tokens are not exposed.
- Incident rows and supplier records are synthetic. No production database, historical data, patient data, or real credentials are used.
- Frontend tests operate on utility inputs and do not call APIs or require a browser unless a utility specifically requires one.

## Coverage targets

- Authentication modules relevant to routes, services, schemas, dependencies, and persistence: at least 70% combined/module coverage, with no exclusions for important auth code.
- Incident Manager endpoint module: at least 60%.
- Supplier Manager endpoint module: at least 60%.
- Frontend utility tests: meaningful happy, failure, and appropriate edge cases for at least three existing utilities.

Coverage requirements are checked against measured results below.

## Baseline verification (before adding tests)

- `uv sync --extra test --no-install-project`: succeeded after installing uv; this populated the isolated `.venv`.
- Initial `uv run pytest`: failed because Flit attempted to build a non-existent `healthcore_monorepo` module. Fixed via `[tool.uv] package = false`.
- Baseline `uv run pytest`: **57 passed, 1 skipped**.
- Baseline `uv run pytest --cov`: **57 passed, 1 skipped**, overall coverage **90%**. Module-level baseline: authentication router 92%, auth service 88%, auth database 88%, incident router 91%, supplier router 96%. This is repository-wide coverage, not an authentication-only aggregate.
- Baseline emitted dependency deprecation warnings (Starlette/httpx TestClient and Pydantic supplier schema); unrelated deprecations are not changed by this assignment.

## Final verification results

### Milestone 5 inventory (verified 2026-12-20)

- Root `.env` is ignored by Git. The inventory engine and seed command explicitly load the root `.env` with `override=False`, so configured process/Codespaces secrets retain precedence. The value of `DATABASE_URL` was not printed or committed.
- Supabase connection succeeded. Inventory initialization created exactly `medical_supplies`, `supply_deliveries`, and `supply_consumptions`; schema inspection found no public `user`/`users` table and no persisted `medical_supplies.current_stock` column.
- `uv run --no-project python -m scripts.seed_inventory`: first run inserted **6 supplies, 4 deliveries, 3 consumptions**; second run inserted **0, 0, 0**. The seeded stock was independently computed from live movements: HCR-PPE-001 `150 - 25 = 125`; HCR-PPE-002 `80 - 10 = 70`; HCR-WND-001 `40 - 0 = 40`; HCR-DIAG-001, HCR-DIAG-002, HCR-MED-001 each `0`. The movement rows include TinyDB UUID audit values.
- All six authenticated Supabase API routes succeeded: `GET /inventory/products` 200, `POST /inventory/products` 201, `GET /inventory/products/{id}` 200, `POST /inventory/orders/inbound` 201, `POST /inventory/orders/outbound` 201, and `GET /inventory/orders` 200. Added smoke-test movements returned the authenticated TinyDB user's UUID.
- Live invalid consumption type and out-of-range clinic tests returned 422. Over-consumption returned 400 with the exact required insufficient-stock message and no database write. A simultaneous two-request attempt to consume one unit yielded HTTP `[201, 400]`, one committed row, and zero remaining stock, verifying the PostgreSQL row lock/transaction check. Tests used additive unique synthetic rows; no deletes or changes to existing records were performed.
- Counts after live endpoint/transaction checks were **8 supplies, 6 deliveries, 5 consumptions** (including the six seeded-plus-additive smoke supply rows and their movements). Two uniquely named smoke supplies and their records were intentionally retained; no cleanup was performed to honor the non-destructive requirement.
- Full Python command `uv run --no-project --extra test --extra data-analysis pytest -q --cov --cov-report=term-missing`: **79 passed**, **93% overall coverage** (4 existing dependency/schema deprecation warnings). Inventory-specific coverage: database adapter **65%**, router **92%**, models and schemas **100%**, inventory tests **100%**. The `--extra` options are ignored in `--no-project` mode, but pytest/coverage/data-analysis dependencies were available in the active environment.
- Jest and frontend production builds were **not run**: `npm` and `node` are unavailable on `PATH` in the current shell. `node_modules` and local Jest/Vite shims exist, but the available VS Code-bundled Node binaries cannot execute in this container (missing runtime loader), so invoking them would not provide a valid build/test result.
- `git diff --check` passed. `.env` remains ignored. No commit, push, branch operation, merge, or PR was performed; `tatus` was not modified.

- The test plan document was created during this work and was not found in repository history before the new tests; it is not claimed to predate test implementation.
- From the repository root, `uv run pytest --collect-only`: **75 collected**. `uv run pytest`: **75 passed, 0 skipped**, including both pandas CLI tests. `uv run pytest --cov --cov-report=term-missing`: **75 passed**, overall measured coverage **93%**.
- Targeted command for `services/healthcore_api/tests/{test_auth,test_incidents,test_suppliers}.py`: **61 passed**. Targeted module coverage: `routers/auth.py` **96%**, `services/auth.py` **95%**, `database/auth.py` **90%**, `routers/incidents.py` **91%**, `routers/suppliers.py` **100%** (combined target-module coverage **94%**). Incident and supplier targets exceed 60%; relevant auth modules exceed 70%.
- Backoffice `npm run test:coverage`: **12 passed**. Shared utility coverage: **92.13% statements**, **82.17% branches**, **93.47% functions**, **91.90% lines**. Per-module line coverage: collections **95.45%**, search **93.75%**, transformations **87.77%**, validations **97.77%**.
- Production builds: backoffice `npm run build` **passed** (Vite 5.4.21); website `npm run build` **passed** (Vite 6.4.6).
- Final backoffice dependency audit: **20 findings (19 moderate, 1 high)**. The high finding is direct development dependency Vite (`<=6.4.3`, installed 5.4.21; `GHSA-587h-7wmj-h5pm`); the audit proposes Vite 8.4.2, a major-version upgrade, so it was not applied without approval. Moderate findings include direct Jest and ts-jest plus transitive Jest/Babel/Istanbul/glob/minimatch/test-exclude and esbuild toolchain dependencies. These are development dependencies; no production dependency advisories were reported. No `npm audit fix --force` or major upgrade was run. Website audit: **0 vulnerabilities**. Re-run `npm audit` as advisories and lockfiles can change.
- The final verification commands were `uv run pytest --collect-only`, `uv run pytest`, `uv run pytest --cov --cov-report=term-missing`, the targeted command above, backoffice `npm run test:coverage`, backoffice `npm run build`, website `npm run build`, and `git diff --check`.
- `git diff --check` and repository status are checked after final verification. No commit, push, branch change, merge, or PR was performed. The `tatus` file was not edited.
- Limitations: four existing Python deprecation warnings remain; audit findings remain unresolved pending an approved compatible dependency strategy. Test chronology cannot be asserted beyond the available git history.
