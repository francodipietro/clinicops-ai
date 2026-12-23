# ADR 0003: PostgreSQL and the API boundary

**Status:** Accepted with spec002 approval on 2026-12-23; implemented for the local synthetic MVP. This replaces the DuckDB runtime-storage choice in ADR 0001; the monolithic domain boundaries remain.

## Context and decision

The owner selected an API-first application, FastAPI and PostgreSQL, with an eventual TypeScript frontend. Keep Python generation, analytics and forecasting inside one backend and expose versioned, validated HTTP endpoints. The temporary Streamlit UI consumes the API for operational data. PostgreSQL stores immutable synthetic dataset identities, provenance, sessions and appointments. Explicit creation reuses a matching configuration/seed/generator version; reads do not mutate datasets.

Use psycopg for database access and transactional bulk loading, Alembic and SQLAlchemy for schema migrations, and Docker Compose for local PostgreSQL. Migrations, API versions and Python dependencies are recorded in the repository. A development dataset quota bounds retained synthetic datasets; no automatic deletion is performed.

## Alternatives and consequences

DuckDB has less operational overhead for a standalone local analytical file, but the owner selected PostgreSQL and it supplies persistent relational constraints and transaction handling for the proposed API boundary. Existing DuckDB/JSON exports remain a legacy reproducibility path and are not deleted. PostgreSQL introduces a running service, credentials, migrations, persistent storage and integration-test setup. Local Compose and an isolated temporary test database make those costs visible and reproducible. No performance comparison or production suitability is claimed.

Psycopg provides parameterized access and PostgreSQL bulk loading without introducing an ORM in the domain layer. An asynchronous driver could support high concurrent I/O, but no such requirement or benchmark exists for this local slice. Alembic provides an explicit migration history; hand-applied SQL would reduce tooling but make version tracking and repeatable verification more manual. SQLAlchemy is used by the migration environment, not to require ORM models.

A single combined migration to a new TypeScript frontend would avoid a temporary HTTP adapter, but would make it harder to separate data-equivalence regressions from visual changes. The owner selected two specifications; Streamlit remains temporary and its replacement is outside spec002. Authentication, external exposure and real data require separate design and authorization.

## Recovery

Versioned migrations avoid silent replacement of existing datasets. Destructive downgrade is disabled; local synthetic data can be backed up and restored to a new database as described in `docs/design/postgres-operations.md`. Reverting application code and returning to the spec001 export workflow does not delete PostgreSQL data or existing files.
