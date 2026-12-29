# SDD repository context

## Purpose and current state

ClinicOps AI is an independent healthcare operations portfolio project, initially using synthetic data. It supports operational decisions, not diagnosis or treatment. The initial repository contained a README, Apache 2.0 license and Git configuration. The repository contains a local synthetic MVP and an automated test suite.

## Stack and structure

The application uses Python, pandas, scikit-learn, FastAPI, PostgreSQL and a React/TypeScript/Vite frontend with Apache ECharts; Streamlit remains a local rollback and DuckDB remains available for legacy synthetic exports. The laboratory comparison runs bounded synthetic event simulations without persisting laboratory datasets; its collection assumptions are in `docs/design/laboratory-methodology.md` and its processing assumptions in `docs/design/laboratory-turnaround.md`. Weekly specialty booking forecasts reconstruct historical as-of snapshots and expose aggregate retrospective evaluation through the API; see `docs/design/weekly-booking-forecast.md`. Application modules: `clinicops/`; frontend: `frontend/`; legacy interface: `app.py`; backend tests: `tests/`; frontend tests: `frontend/tests/`; discovery documents: `docs/discovery/`; specifications: `specs/`. Public documentation, code comments and specifications are in professional English. The interface supports Spanish and English, defaulting to Spanish; commit language: TODO(confirm).

## SDD conventions

The SDD skill defaults apply: `specs/README.md` is the index, `specs/_template.md` the template, and `specs/CONSTITUTION.md` the project rules. Files are `specNNN-<slug>.md`; proposed branches are `spec/NNN-<slug>`, based on integration branch `main` (observed current branch; long-term policy TODO(confirm)). Commit prefix `specNNN:`; merge/rebase and integration mode TODO(confirm). Do not create a branch or commit during specification. Implement only an approved spec. Explicit authorization is required for each commit, push, external publication, and deployment. No AI attribution in commits, PRs, tickets or comments.

## Commands

For the Python components: create an environment with `python3 -m venv .venv`, install development tools with `.venv/bin/pip install -e ".[dev]"`, run tests with `.venv/bin/pytest -q`, lint with `.venv/bin/ruff check clinicops app.py tests migrations`, format with `.venv/bin/ruff format clinicops app.py tests migrations`, and type-check with `.venv/bin/mypy clinicops --ignore-missing-imports`. Generate the demonstration with `.venv/bin/python -m clinicops --output demo-output --seed 42`; start PostgreSQL with `docker compose up -d postgres`, apply migrations with `.venv/bin/alembic upgrade head`, run the API with `.venv/bin/uvicorn clinicops.api:app --host 127.0.0.1 --port 8000`, run the current interface with `cd frontend && npm ci && npm run dev`, and run the legacy interface with `.venv/bin/streamlit run app.py --server.address 127.0.0.1`. Frontend checks: from `frontend/`, `npm run lint`, `npm run format:check`, `npm run typecheck`, `npm test`, `npm run build`, and `npm run test:e2e`; the browser suite requires Docker and Playwright Chromium. Integration tests require Docker and a separate disposable database container. See `docs/design/postgres-operations.md` for recovery. Build commands: TODO(confirm as needed).

## Reading map

All work: this file, the constitution, index, relevant approved specs, and repository instructions (`CLAUDE.md`; `AGENTS.md` is a symlink to it). Product discovery: `docs/discovery/initial-discovery.md`. Implementation-specific data, model, simulation, security and operational documents will be added when applicable.

## Change recipes and questions

Recipes for screens, APIs, data sources and schemas: TODO(confirm after architecture). For each spec establish its user, operational decision, input availability, data provenance, constraints, acceptance evidence and reversible migration or rollback. Ask the owner about business thresholds and assumptions.

## Specification checklist

Use the SDD checklist. Also verify synthetic-only data, no clinical decision support, distinguish observed/synthetic/predicted/simulated values, reproducible generation, leakage controls, uncertainty, limitations, access restrictions where applicable, and traceability. Validate personas with the owner; do not describe synthetic results as real-world evidence.

## Constraints and definition of done

Never include real patient data, proprietary facility information or secrets. External publication requires explicit authorization. No unrestricted SQL or arbitrary commands for an assistant. No unsupported compliance claims. A spec is done only after its acceptance criteria, appropriate automated checks, documentation and traceability are complete, local verification is reported, and the relevant SDD closure process is followed. Actual commands and deployment policy remain TODO(confirm).

## Template overrides and Jira

No overrides or Jira integration established. This context uses the SDD default workflow; English section names serve the user’s documentation requirement.
