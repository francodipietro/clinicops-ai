# spec002 proposed API and persistence contract

**Status:** Approved on 2026-12-23; implemented and locally reviewed by the owner; closure pending. All datasets are synthetic. The backend is local-only and unauthenticated in this increment; this is not a production or real-data deployment model.

## Reproducibility baseline

On 2026-12-23, using the checked-in generator version 0.2.0, `GenerationConfig(seed=42)` and the existing local Python environment, a read-only run produced 3,128 sessions, 21,888 appointments and 1,564 specialty-day rows. Across the historical noon snapshots there were 21,207 booked appointments, 2,710 no-shows, 909,900 available minutes and 636,210 booked minutes. Calibration selected the baseline; the training period ends before 2025-01-01 and calibration before 2025-04-01. These values are synthetic fixtures, not real-world findings or performance benchmarks. The implementation must compare the full records and outputs, not just these aggregates. Reproduce using `GenerationConfig`, `generate`, `validate`, `daily_metrics` and `evaluate` in the current `clinicops` package.

## Dataset lifecycle

- `POST /api/v1/datasets` accepts a JSON object containing `seed` as an integer from 0 to 2,147,483,647. For spec002, other generation parameters use the checked-in default 18-month configuration. The server supplies the generator version and complete normalized configuration; callers cannot submit arbitrary code or paths.
- The logical identity is the unique combination of generator version and all normalized configuration fields including seed. Its external `dataset_id` is an opaque stable identifier. Publish records and provenance atomically; concurrent equivalent requests resolve to the same ready dataset. A completed dataset is immutable.
- Return `201` for a newly created dataset and `200` when it already exists, with identical dataset identity and provenance. A local configurable maximum of 20 retained datasets is proposed; after the limit return `409` with a machine-readable `dataset_limit_reached` error for a new identity while continuing to serve existing datasets. This is an operational development bound, not a business limit. No deletion endpoint is in scope.
- The temporary dashboard explicitly calls the dataset operation for its default or user-selected seed and subsequently identifies the returned dataset in read requests. Read-only GET requests never create, replace or delete data. A failed or interrupted creation exposes no partially ready dataset.

## Read endpoints

All routes use `/api/v1`; operational results use UTF-8 JSON, stable machine-readable English identifiers, JSON `null` for unavailable values, and include a `dataset` provenance object with `dataset_id`, `origin: synthetic`, generator version and normalized config. Date and timezone-bearing timestamp values use ISO 8601. Response localization belongs to the UI.

| Method and path | Input | Response |
| --- | --- | --- |
| `GET /health` | None | API and PostgreSQL readiness; `503` when the database is unavailable. |
| `GET /datasets/{dataset_id}` | Dataset ID | Provenance, available specialties and appointment-date range. |
| `GET /datasets/{dataset_id}/metrics` | Optional inclusive `start_date`, `end_date`; repeated `specialty` | Provenance and one row per specialty-day with booked and outcome counts, available and booked minutes, rates and utilization; null for zero denominators. |
| `GET /datasets/{dataset_id}/forecasts` | Required `date`; optional repeated `specialty` | Provenance, simulated prior-day noon cutoff and rows containing specialty, booked count, expected no-shows and interval bounds; insufficient estimates are null with a reason. |
| `GET /datasets/{dataset_id}/evaluation` | Optional repeated `specialty` | Provenance, chronological split boundaries, selected model and specialty-level baseline/alternative MAE, signed error, sample counts, interval coverage/width, cancellations and reschedules. |

A missing ID returns `404`. Invalid seed, date, date order, specialty or unsupported parameter returns a documented `422` JSON error; date filters outside the dataset are rejected rather than silently extended. An unsupported HTTP path returns `404`. A write request without a valid content length returns `411`; a body larger than 4 KiB returns `413`. An unavailable database returns `503` without fabricated values. Successful queries with no matching rows return an empty list. Error payloads contain a stable code and human-readable explanation; they must not include connection strings or secrets. No endpoint returns patient identifiers, arbitrary SQL or unrestricted command execution.

## Proposed persistence and operations

PostgreSQL is the sole primary runtime database for this slice. Store dataset identity, source/configuration and generator version, sessions and appointments with relational references and time constraints; data may be transformed in Python using the existing calculation modules. Keep timestamps timezone-aware and preserve cutoff semantics. Retain existing DuckDB and JSON exports without automatic deletion; they are legacy reproducibility artifacts, not the new API's runtime source. Their long-term removal or support is outside spec002.

Provide a Docker Compose PostgreSQL service for local development and integration tests, with a dedicated isolated test database and persistent development volume. A locally installed compatible server may be used through the same environment-based connection configuration. Credentials are local development configuration, not committed production secrets. Use versioned migrations and document initial setup and a reversible recovery procedure. Do not delete existing databases or volumes as part of startup, migration or tests. PostgreSQL, driver, migration and API package versions must be locked during implementation and recorded in the repo.

The API service may access PostgreSQL directly as part of the Python backend; the browser and temporary dashboard access operational data only through the API. Local CORS origins and request sizes are limited explicitly. Authentication, externally reachable deployment and real data are outside this specification.
