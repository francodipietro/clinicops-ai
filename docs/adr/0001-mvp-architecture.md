# ADR 0001: Proposed MVP architecture

**Status:** Accepted for spec001; the DuckDB runtime-storage choice is superseded by [ADR 0003](0003-postgresql-api-boundary.md) for spec002.

## Context

The MVP needs reproducible synthetic appointment data, historical metrics, a temporally evaluated aggregate forecast and a local, decision-oriented interface. It has no streaming, external integration or multi-user deployment requirement. All data is synthetic. No actual workload benchmark exists.

## Proposed decision

Use a local Python modular monolith with explicit modules for synthetic generation and ingestion, validation and storage, analytics, forecasting, and presentation. Propose DuckDB for local analytical storage, pandas for tabular processing, scikit-learn for the baseline and alternative model, and Streamlit for the local interactive interface. Store versioned configuration and reproducibility metadata alongside generated artifacts; use a documented provider boundary for future sources. Run processing in batches. The interface calls application services rather than computing business metrics independently. Development commands, exact package versions and supported operating systems will be established during planning, before implementation.

## Alternatives and consequences

- PostgreSQL supports concurrent and service-oriented deployments, but adds a server and operational setup without a demonstrated MVP need. DuckDB is local and suited to analytical queries; concurrent writes and multi-user operation are limitations and future migration requires validation.
- A React/TypeScript frontend and separate API allow richer UI and deployment independence, but increase tooling and integration work. Streamlit offers a smaller local slice; its interface flexibility and production access controls are limited. A conventional web stack can be reconsidered for later increments.
- Streaming and distributed services add operational overhead without a stated latency requirement; batch processing is sufficient for a daily snapshot.
- A hosted dashboard or LLM adds cost and external data flows without being needed for this decision. Neither is required.

## Security, reversal and evidence

Bind the demo to localhost and use only synthetic data; no authentication or network-facing deployment is implied. Never treat the demo as ready for real healthcare data. Keep data access behind a provider interface and export to standard formats so a future storage or interface replacement can be assessed without changing business definitions. Reversal entails replacing affected adapters and rerunning acceptance tests; no migration has been performed. These are design judgments, not benchmark findings.
