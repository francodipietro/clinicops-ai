# ClinicOps AI

An independent, open-source portfolio demonstration of outpatient operations analytics using **synthetic data only**. The MVP explores appointment attendance and assigned consultation capacity, and estimates aggregate no-shows to support human reminder-workload planning. It does not estimate the effect of reminders, identify patients for outreach, or provide clinical advice.

## Run locally

Python 3.11 or later and a local PostgreSQL server are required. The tested environment uses Python 3.14, Docker and Docker Compose; exact Python dependency versions are in `requirements-lock.txt`. The demo is unauthenticated and binds to localhost. Do not use real patient data.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-lock.txt
.venv/bin/pip install -e '.[dev]'
docker compose up -d postgres
.venv/bin/alembic upgrade head
.venv/bin/uvicorn clinicops.api:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```bash
.venv/bin/streamlit run app.py --server.address 127.0.0.1
```

Open the local URL printed by Streamlit. The API schema is available at `http://127.0.0.1:8000/docs`. Streamlit defaults to Spanish and a light theme; the top control switches between Spanish and English. Streamlit obtains operational data through the API, which stores and reuses synthetic datasets in PostgreSQL. Changing the seed explicitly creates or reuses a dataset; a local configurable 20-dataset limit prevents unlimited creation, and no automatic deletion occurs.

The default development URL is `postgresql://clinicops:clinicops_local_only@127.0.0.1:55432/clinicops`. Override it with `CLINICOPS_DATABASE_URL` to use another compatible local server. `CLINICOPS_API_URL` defaults to `http://127.0.0.1:8000/api/v1`; `CLINICOPS_MAX_DATASETS` defaults to 20. These are local demo settings, not production credentials. Run migrations before starting the API. The application has no live healthcare integration and needs no LLM subscription.

The previous `python -m clinicops --output demo-output --seed 42` command remains available as a legacy reproducibility export to DuckDB, JSON and CSV; it is not the API's runtime database. No existing exports are deleted. See [database setup and recovery](docs/design/postgres-operations.md).

```bash
.venv/bin/pytest -q
.venv/bin/ruff check clinicops app.py tests migrations
.venv/bin/ruff format --check clinicops app.py tests migrations
.venv/bin/mypy clinicops --ignore-missing-imports
```

The integration suite requires Docker and creates a dedicated disposable PostgreSQL container, separate from the development volume. It does not delete existing databases or volumes.

## Interpretation

Historical outcome rates describe the resolved synthetic bookings active at noon on the preceding day. Utilization is booked minutes divided by available assigned professional and room session minutes at that snapshot. The empirical interval has nominal 80% coverage, not a coverage guarantee. Baseline and alternative model comparisons use a chronological split and synthetic data; the results provide no evidence of real-world effectiveness or business impact. Capacity does not measure unmet demand.

Read the [synthetic dataset and dictionary](docs/design/synthetic-data.md), [evaluation report](docs/design/model-evaluation.md), [architecture](docs/architecture.md), [forecast methodology](docs/adr/0002-forecast-evaluation.md), and [approved specification](specs/spec001-appointment-attendance-capacity.md). The project has not been deployed at or endorsed by a healthcare organization. Future real-data integration requires a separately authorized security, privacy, access-control and validation effort; no regulatory compliance is claimed.

## Current limitations

The generator uses simple independent distributions and a constrained rescheduling rule; it is not calibrated to a real center. It has no variable duration, seasonality, room-specific downtime or real demand data. Availability is assumed to be known at the snapshot. The application is local and single-user; its forecasts are retrospective examples, with no live ingestion, automated outreach or decision automation. Simulation, optimization, laboratory and conversational features are later candidates, not part of this MVP.
