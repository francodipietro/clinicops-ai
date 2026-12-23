# API-first architecture: discovery and migration proposal

## Context

On 2026-12-23 the owner requested a Python/FastAPI backend, a JavaScript or TypeScript frontend, API-based data access, animated Apache ECharts, and PostgreSQL as the database engine. The owner selected TypeScript for the frontend. The current application is a local Streamlit interface that directly invokes Python generation, analytics and forecasting; spec001 was reviewed, closed, integrated and pushed to main on 2026-12-23. Inspection on 2026-12-23 identified four dashboard tabs, three data tables and one historical line chart in `app.py`; `.venv/bin/pytest -q` reported 22 passing tests. These are project observations, not performance benchmarks.

## JavaScript and TypeScript

JavaScript has lower initial setup and allows rapid experiments, with the same runtime language used by browsers. API contracts can be documented with JSDoc and checked selectively, but enforcement depends more on conventions and review. TypeScript adds static checking, clearer API data contracts and safer refactoring across a growing interface; it requires a build/type-check step, additional type maintenance and careful handling of values from network boundaries. TypeScript compiles to JavaScript, and its types do not validate network responses at runtime. FastAPI must validate requests and responses; the frontend must handle malformed responses and API failures explicitly.

The owner selected TypeScript. React with TypeScript and Vite is a proposed UI combination, subject to the UI specification: React helps structure a growing interactive dashboard, while Vite supplies development and build tooling. Vanilla TypeScript would reduce framework dependencies for a small interface but requires more manual state and UI composition; React adds dependency and build costs. Neither requires introducing distributed business services.

## Proposed boundaries

Keep one Python application with generation, analytics and forecasting as internal modules, persist the application dataset and generation provenance in PostgreSQL, and expose results through a versioned FastAPI HTTP interface. PostgreSQL is the proposed primary runtime database; existing DuckDB exports and JSON artifacts must not be deleted automatically. Docker Compose is proposed for local PostgreSQL and isolated integration tests; the precise database driver and migration tool remain implementation choices. The browser requests all operational datasets, filters, metrics, forecasts, evaluation results and provenance through that interface. Static UI labels and frontend resources need not be fetched from the data API. Internal Python modules and the reproducibility CLI may call domain services directly; this proposal does not require a backend service to call its own HTTP endpoints. The API is a public *software interface*, not a public internet deployment.

API responses must preserve synthetic-data labels, cutoff times, units, uncertainty, missing values and provenance, and never expose patient identifiers in aggregate dashboard data. Validate input and serialization at the boundary, restrict origins and resource-intensive generation parameters, and keep the initial setup local and synthetic-only. No authentication is implied by localhost; external or real-data deployment needs separate authorization, access controls and validation. Separate browser and API processes do not require microservices.

The eventual TypeScript frontend consumes the documented API and renders the existing historical chart and any separately approved charts with Apache ECharts. Animations should be meaningful, respect reduced-motion preferences, and have accessible labels and a non-graphical equivalent. Charts must display values supplied by the API, not recompute business metrics in the browser.

## Sequencing proposed for SDD review

1. **spec002 — PostgreSQL, API boundary and equivalence.** Persist synthetic datasets in PostgreSQL with controlled schema migration and expose the existing services and keep the existing Streamlit interface temporarily, changed to consume the API for operational data. Preserve the current output and behavior, verified against deterministic seed/configuration fixtures. This is a transition, not the final frontend.
2. **Later UI spec — TypeScript and ECharts.** Replace Streamlit with the new browser interface, consume the API exclusively for operational data, preserve the existing decision flows and bilingual behavior, and define animated ECharts and accessibility acceptance criteria. Visual changes require their own baseline and approval. No detailed spec is pre-approved here.
3. **Laboratory increment.** Continue discovery separately; validate the prioritized waiting-time problem and create its own approved specification when ready.

This split keeps one independently verifiable vertical slice during migration. It introduces a temporary Streamlit-to-API adapter, which adds short-lived work but enables API contracts and numerical parity to be verified before the visual redesign. The owner selected this two-spec sequence and approved spec002 on 2026-12-23. The TypeScript/ECharts frontend specification has not yet been prepared or approved.

## Open decisions

- spec001 was closed and pushed to main; further commits, pushes and integration require explicit authorization.
- Approve the API and parity criteria in spec002; determine exact contract and error cases while reviewing it.
- For the later UI, review framework, chart scope, responsive behavior, reduced-motion support, and where the language control belongs. The previous native Streamlit menu cannot host custom controls; the desired placement in the replacement frontend has not been decided.

## PostgreSQL considerations

PostgreSQL provides relational integrity constraints and transactional updates, which suit persistent synthetic datasets and future integration boundaries. It requires a running server, configuration, schema migrations, connection management and a local development/test strategy; DuckDB requires less infrastructure for a standalone embedded analytical file. These are architecture trade-offs, not performance claims. No real-world deployment readiness or compliance is implied.

The owner selected persistence and reuse of each synthetic dataset. Identify datasets using the normalized generator configuration, seed and generator version; treat published dataset records as immutable. Loading must be explicit, bounded, reproducible, transactional and idempotent, including under concurrent requests. Reads must not silently regenerate or delete datasets. A temporary dashboard seed selector may request a bounded synthetic dataset through a controlled API write if necessary, while analytics routes remain read-only. The proposed identity behavior, seed bounds, quota and failure cases are specified in [the API contract](../design/spec002-api-contract.md) for owner review. PostgreSQL migrations must be versioned, reversibility documented and the test database isolated. Preserve existing artifacts unless a later owner-authorized action says otherwise.
