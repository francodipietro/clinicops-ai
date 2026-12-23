# spec002 — PostgreSQL and API boundary for the existing operations dashboard

| Field | Value |
| --- | --- |
| **Status** | Done (2026-12-23) — implemented in 3244be9, merged in 71042f1 |
| **Date** | 2026-12-23 |
| **Branch** | `spec/002-api-boundary` |
| **Depends on** | spec001 — done (2026-12-23); integrated and pushed to main |
| **Constitution** | Compliant in intent; verification pending |

## Context and problem

The owner requested PostgreSQL as the database engine, an API-first Python backend using FastAPI and selected a TypeScript frontend with animated Apache ECharts for the eventual application. As inspected on 2026-12-23, `app.py` calls the synthetic generator, analytics and forecasting directly from Streamlit. Its four tabs, three tables and one historical line chart have no independent HTTP contract; `.venv/bin/pytest -q` returned 22 passing tests. A measured seed-42 baseline is recorded in the [API contract](../docs/design/spec002-api-contract.md). The owner reviewed spec001; it was closed, integrated and pushed to main on 2026-12-23. A migration must preserve its operational calculations, transparency, language choices and synthetic-only safety boundaries. See [architecture discovery](../docs/discovery/api-first-architecture.md).

## Goals and non-goals

Persist synthetic application datasets in PostgreSQL, establish an explicit, versioned FastAPI contract for the data currently consumed by the dashboard, then make the existing Streamlit frontend consume that contract as a temporary transition. Preserve existing results and user-visible operational behavior for identical inputs. Leave the application locally runnable and independently verifiable.

This spec does not deliver the final TypeScript frontend, ECharts animations, new visualizations, changed KPIs, laboratory features, real patient data, authentication, public deployment, microservices or automated decisions. A later approved UI spec will cover the requested TypeScript and ECharts migration. The owner selected this division into two specifications on 2026-12-23. Internal Python modules and the reproducibility CLI may invoke domain services directly; every operational data request from the dashboard must go through the API.

## Requirements and acceptance criteria

Test names are proposed and have not been implemented or run. Equivalence means zero differences for exact counts, categories, date boundaries, selection semantics, null states and provenance; for finite floating-point values compare with absolute tolerance `1e-10`, and compare NaN as JSON null. The same seed, date window and library versions must be used for both implementations.

- **R1 — Operational data contract.** WHEN the dashboard requests supported synthetic operational data, THE SYSTEM MUST return a versioned, documented API response containing the requested values, units or definitions, applicable cutoff and provenance. **Acceptance:** `test_api_contract_and_provenance` validates OpenAPI schemas and response payloads for configuration, filters, historical metrics, forecasts and model evaluation.
- **R2 — Numerical equivalence.** WHEN an API response is requested for a fixed synthetic dataset and supported filters, THE SYSTEM MUST preserve the corresponding current domain-service results. **Acceptance:** `test_api_domain_equivalence_seed42` compares all specialty-day rows, outcome counts, minutes, rates, forecast points and intervals, selected model and evaluation summaries across the full 18-month default dataset and representative filtered and empty cases; differences must meet the equivalence rule above.
- **R3 — Dashboard data boundary.** WHEN the existing dashboard displays operational data, THE SYSTEM MUST obtain that data from the API instead of calling generator, analytics or forecasting modules from the UI process. **Acceptance:** `test_dashboard_uses_api_only` verifies network calls and fails if the UI imports or invokes those domain modules; `test_dashboard_api_unavailable` verifies a clear, localized error without fabricating data.
- **R4 — Preserve decision flows.** WHEN users operate the migrated dashboard, THE SYSTEM MUST retain the spec001 historical, forecast, evaluation and assumptions views, filters, Spanish and English support, Spanish default and light default. **Acceptance:** `test_dashboard_equivalent_user_flows` verifies both languages, retained selections, data states and synthetic/forecast labels against the existing UI contract.
- **R5 — Constrained boundary.** WHEN the API receives malformed, unsupported or excessive inputs, THE SYSTEM MUST reject them using documented error responses without executing arbitrary queries or commands. **Acceptance:** `test_api_invalid_and_bounded_inputs` covers invalid dates, unknown specialties, invalid seeds, unsupported paths and configured resource limits. API responses used by the dashboard expose no patient identifiers.
- **R6 — Reproducible local operation.** WHEN a developer follows the documented local instructions, THE SYSTEM MUST start the API and temporary dashboard using the documented environment including PostgreSQL and reproduce the fixed-seed reference results. **Acceptance:** `test_api_dashboard_local_workflow` starts both components in a clean supported environment and checks API health, documented schema and a representative dashboard flow; documentation records dependencies, commands and rollback.

- **R7 — Persistent synthetic data.** WHEN a validated synthetic dataset is loaded, THE SYSTEM MUST persist it in PostgreSQL under an identity derived from its normalized generation configuration, seed and generator version, so that it can be reused after a service restart. **Acceptance:** `test_postgres_persistence_and_provenance` loads a seeded dataset, restarts the API and verifies records and provenance; repeating the same load, including concurrent requests, returns the same dataset identity without duplicate records, while a different seed, configuration or generator version has a distinct identity.
- **R8 — Integrity and atomicity.** WHEN a dataset load violates referential or temporal integrity, THE SYSTEM MUST reject the load without leaving partial dataset records. **Acceptance:** `test_postgres_atomic_load_and_integrity` verifies foreign-key and uniqueness constraints, invalid event chronology, a forced mid-load failure and transaction rollback in an isolated PostgreSQL test database.
- **R9 — Versioned schema.** WHEN a developer provisions a clean supported environment, THE SYSTEM MUST apply versioned schema migrations and provide a documented way to recover or roll back the local synthetic database. **Acceptance:** `test_postgres_migrations_and_recovery` applies migrations to an empty isolated PostgreSQL database, verifies the schema and documented recovery procedure, and confirms no existing dataset is silently deleted.

## Design and decisions

- **D1:** The owner selected FastAPI and Python for the backend and TypeScript for the final frontend. The API exposes internal domain services; local processes do not imply microservices. The proposed routes, request and response behavior, dataset lifecycle and error cases are specified in the [API contract](../docs/design/spec002-api-contract.md), which is part of this draft. Requests use validated schemas and versioned routes; all operational reads select a previously created dataset. Synthetic generation is an explicit bounded write; GET analytics routes do not mutate data.
- **D2:** Recommend this structural migration before the ECharts/TypeScript visual change. Alternative: replace everything simultaneously, requiring fewer temporary adapters but increasing difficulty isolating numerical regressions and UI changes. The owner selected this sequencing (Q1).
- **D3:** Keep seed and configuration provenance and synthetic indicators attached to returned results. Translate in the UI; API values, units and category identifiers must be consistent between languages. Serialize missing values as null, never non-standard JSON NaN.
- **D4:** API-first applies to all operational data consumed by the interface, not to static UI copy or calls between backend modules. The local CLI may continue to use domain services directly for reproducibility.
- **D5:** The owner selected PostgreSQL as the database engine. Use PostgreSQL as the proposed primary application store for synthetic sessions, appointments and dataset provenance, with versioned schema migration and atomic, idempotent loads. Per owner decision, retain and reuse distinct datasets rather than replacing an active dataset when the seed changes. Use PostgreSQL via Docker Compose for local development and isolated integration tests, with support for an externally provisioned compatible local server; use psycopg, Alembic and SQLAlchemy with pinned dependencies, without changing the API or business rules. The existing DuckDB and JSON exports are not automatically removed; their long-term role remains an open design decision. No hidden write or deletion should occur on analytics reads.
- **D6:** Keep the interface and API bound to localhost for this increment, with narrowly configured development origins and bounded generation requests. This is not a production security model. No open SQL or arbitrary execution endpoint is permitted.

## Risks and reversal

A PostgreSQL server adds setup, schema and operational overhead compared with an embedded DuckDB file; versioned migrations, isolated tests and documented local provisioning mitigate it. Concurrent local processes add startup and integration complexity; document deterministic launch and API failure states. Inconsistent data versions or rounding could conceal changes; retain domain-service equivalence fixtures and provenance. Unbounded synthetic generation can exhaust resources; validate limits and avoid arbitrary inputs. A failed migration can be reverted as one branch, restoring direct Streamlit calls and spec001's existing local workflow; preserve existing DuckDB and JSON files and document PostgreSQL recovery or disposal separately. No data deletion is implicit. No real-world deployment readiness is claimed.

## Tasks

- [x] **T1** Encode the documented deterministic baseline as parity fixtures and verify the approved API contract, filters, errors and resource limits → R1, R2, R5.
- [x] **T2** Implement versioned FastAPI routes, schemas, validation and local configuration; document OpenAPI and origins → R1, R5.
- [x] **T6** Design and implement PostgreSQL data model, versioned migrations, atomic synthetic dataset loading and local test provisioning → R7–R9.
- [x] **T3** Compare API responses against the existing domain services and cover boundary failures → R1, R2, R5.
- [x] **T4** Adapt Streamlit to consume API operational data only, preserving all user flows, localization and failure handling → R3, R4.
- [x] **T5** Add local workflow and integration verification, update README, architecture, SDD context and traceability; run complete relevant checks and record actual output → R1–R9.

## Traceability

| Requirement | Tasks | Test/evidence | Commit |
| --- | --- | --- | --- |
| R1 | T1, T2, T3, T5 | `test_api_contract_and_provenance` | 3244be9 |
| R2 | T1, T3, T5 | `test_api_domain_equivalence_seed42` | 3244be9 |
| R3 | T4, T5 | `test_dashboard_uses_api_only`, `test_dashboard_api_unavailable`, `test_localized_labels_are_normalized_before_api_request`, `test_api_dashboard_local_workflow`, `test_health_requires_current_schema` | 3244be9 |
| R4 | T4, T5 | `test_dashboard_equivalent_user_flows`, `test_browser_language_event_keeps_specialty_selection`, `test_localized_labels_are_normalized_before_api_request` | 3244be9 |
| R5 | T1, T2, T3, T5 | `test_api_invalid_and_bounded_inputs`, `test_api_dataset_quota_error_is_structured` | 3244be9 |
| R6 | T5, T6 | `test_api_dashboard_local_workflow`, `test_health_requires_current_schema` | 3244be9 |
| R7 | T5, T6 | `test_postgres_persistence_and_provenance`, `test_api_restart_preserves_dataset`, `test_concurrent_api_creates_one_dataset`, `test_dataset_identity_covers_configuration_and_generator_version` | 3244be9 |
| R8 | T5, T6 | `test_postgres_atomic_load_and_integrity` | 3244be9 |
| R9 | T5, T6 | `test_postgres_migrations_and_recovery`, `test_health_requires_current_schema` | 3244be9 |

## Verification evidence

Verified on 2026-12-23 on an uncommitted working tree based on `e8ce507`:

- `.venv/bin/ruff format --check clinicops app.py tests migrations`: 23 files already formatted; `.venv/bin/ruff check clinicops app.py tests migrations`: all checks passed; `.venv/bin/mypy clinicops --ignore-missing-imports`: no issues in 10 source files.
- `.venv/bin/pytest -q`: **38 passed in 91.32s**, including full held-out forecast equivalence, concurrent synthetic dataset creation, PostgreSQL isolation, transaction rollback, migration recovery, API and dashboard behavior. This run preceded the subsequent schema-readiness guard.
- After adding the schema-readiness guard: `.venv/bin/pytest -q tests/test_api.py::test_health_requires_current_schema tests/test_api.py::test_api_contract_and_provenance tests/test_api.py::test_api_dashboard_local_workflow`: **3 passed in 9.91s**; lint and type checking also passed. The full suite has not been rerun after that guard.
- Regression correction on 2026-12-23: targeted tests covering translated API identifiers, validation messages, browser-equivalent language changes, existing bilingual views and API failure handling reported **10 passed in 43.43s**; Ruff and mypy passed. After a subsequent widget-state refinement, the focused language and API-normalization tests reported **5 passed in 24.13s**; Ruff and mypy passed. The full suite was subsequently rerun before closure as recorded below.
- Pre-closure verification on 2026-12-23: `.venv/bin/pytest -q` reported **44 passed in 107.15s**; Ruff lint and format checks passed; mypy reported no issues in 10 source files.
- The PostgreSQL development service and the local API and dashboard were started; their health endpoints returned success. The test database and restore target were isolated inside a disposable container; the development volume was preserved.
- The SDD validator reports the existing non-blocking English-header warnings; the index and status above remain the authoritative human-readable record.

No TypeScript frontend, ECharts charts, real data or external deployment is included. CI is configured but has not been run by the remote service for this uncommitted work. The owner tested the application and API on 2026-12-23 after the language-switch regression was corrected, confirmed that everything works and explicitly requested local closure. No push or deployment was authorized.

## Amendments and open questions

- **2026-12-23 — SDD context maintenance:** Corrected the repository context to describe the existing MVP and tests without implying they are perpetually in implementation. This is covered by T5 and does not change product behavior.

- **2026-12-23 — Owner acceptance:** After the language-switch correction, the owner tested the local application and API and confirmed that everything works. The owner subsequently authorized local commit and closure; no push or deployment was authorized.

- **2026-12-23 — Language-switch regression:** R3 and R4 were violated when Streamlit submitted translated specialty labels after a language change; the API correctly returned 422, but the dashboard incorrectly reported a connection failure. Normalize selected labels to stable API identifiers, retain selections, distinguish validation errors from connection failures and verify the browser-equivalent widget event.

- **Q1 — Resolved by owner:** Use two specifications: first API and calculation equivalence, then the TypeScript frontend and animated ECharts. spec001 was integrated and pushed to main on 2026-12-23; spec002 was implemented in 3244be9 and merged locally in 71042f1.
- **Q2 — Resolved:** The owner approved the proposed API contract, dataset quota and error behavior on 2026-12-23.

- **Q3 — Resolved for spec002:** Persist and reuse each synthetic dataset, identifying it by seed, normalized configuration and generator version. PostgreSQL is the sole primary runtime database; preserve existing DuckDB/JSON exports as legacy artifacts. Future removal is outside this spec.
