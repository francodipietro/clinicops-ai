# SDD repository context

## Purpose and current state

ClinicOps AI is an independent healthcare operations portfolio project, initially using synthetic data. It supports operational decisions, not diagnosis or treatment. The initial repository contained a README, Apache 2.0 license and Git configuration. The current local synthetic MVP and tests are under implementation.

## Stack and structure

The approved MVP uses Python, pandas, scikit-learn, DuckDB and Streamlit in a local modular monolith. Application modules: `clinicops/`; interface: `app.py`; tests: `tests/`; discovery documents: `docs/discovery/`; specifications: `specs/`. Public documentation, code comments and specifications are in professional English. The interface supports Spanish and English, defaulting to Spanish; commit language: TODO(confirm).

## SDD conventions

The SDD skill defaults apply: `specs/README.md` is the index, `specs/_template.md` the template, and `specs/CONSTITUTION.md` the project rules. Files are `specNNN-<slug>.md`; proposed branches are `spec/NNN-<slug>`, based on integration branch `main` (observed current branch; long-term policy TODO(confirm)). Commit prefix `specNNN:`; merge/rebase and integration mode TODO(confirm). Do not create a branch or commit during specification. Implement only an approved spec. Explicit authorization is required for each commit, push, external publication, and deployment. No AI attribution in commits, PRs, tickets or comments.

## Commands

For the initial Python components: create an environment with `python3 -m venv .venv`, install development tools with `.venv/bin/pip install -e ".[dev]"`, run tests with `.venv/bin/pytest -q`, lint with `.venv/bin/ruff check clinicops tests`, format with `.venv/bin/ruff format clinicops app.py tests`, and type-check with `.venv/bin/mypy clinicops --ignore-missing-imports`. Generate the demonstration with `.venv/bin/python -m clinicops --output demo-output --seed 42`; run the local interface with `.venv/bin/streamlit run app.py --server.address 127.0.0.1`. Migration and build commands: TODO(confirm as needed).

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
