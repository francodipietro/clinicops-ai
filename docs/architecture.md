# Architecture

ClinicOps AI is a local, synthetic-only outpatient operations demonstration. It does not provide clinical decisions and does not claim real-world deployment readiness.

```mermaid
flowchart LR
    UI[React and TypeScript dashboard] -->|HTTP JSON via local Vite proxy| API[FastAPI API]
    API --> SERVICES[Generation, validation, analytics, forecasting]
    API --> LAB[Synthetic laboratory collection and turnaround simulations]
    SERVICES --> PG[(PostgreSQL synthetic datasets)]
    CLI[Legacy reproducibility CLI] --> SERVICES
    CLI --> EXPORT[DuckDB, JSON and CSV exports]
```

The React/TypeScript dashboard requests operational data through versioned API routes; the previous Streamlit dashboard remains available as a rollback. PostgreSQL stores the normalized configuration, generator version and seed for each immutable synthetic dataset, with sessions and appointments linked to the dataset; appointment rows reference sessions and rescheduled appointments. Analytical calculations and model evaluation use the existing Python services. The CLI may call domain services directly to generate the legacy exports and is not a source for API runtime data.

The API exposes dataset creation/reuse, metadata, daily metrics, forecasts and evaluation. It validates parameters, bounds dataset creation, returns null for unavailable values and does not expose patient identifiers or arbitrary SQL. The localhost development setup is unauthenticated; access control and real data require a separate approved initiative. See [the API contract](design/spec002-api-contract.md), [database operations](design/postgres-operations.md), [synthetic data](design/synthetic-data.md) and [model evaluation](design/model-evaluation.md).

The historical chart uses Apache ECharts, with a table alternative and reduced-motion support. The bounded laboratory comparison API runs isolated synthetic event simulations without writing laboratory datasets to PostgreSQL. The laboratory dashboard shows paired scenario results, modeled feasibility and administrative capacity trade-offs; see the [laboratory methodology](design/laboratory-methodology.md).

The laboratory processing and result-availability comparison uses an in-memory adapter over the usual-capacity collection simulation and runs paired processing and pickup scenarios. It returns aggregate data only; no laboratory event or patient data is stored. See the [turnaround methodology](design/laboratory-turnaround.md) and [API contract](design/laboratory-turnaround-api.md).

The weekly booking forecast service reconstructs issue-time snapshots from the selected synthetic dataset and runs a bounded retrospective comparison of a rolling baseline and a regularized count model. The API returns aggregate forecasts, uncertainty and held-out evaluation to the bilingual planning view, with no new persistence or patient-level output. See the [methodology](design/weekly-booking-forecast.md) and [API contract](design/weekly-booking-forecast-api.md).
