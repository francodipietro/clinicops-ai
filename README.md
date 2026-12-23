# ClinicOps AI

An independent, open-source portfolio demonstration of outpatient operations analytics using **synthetic data only**. The MVP explores appointment attendance and assigned consultation capacity, and estimates aggregate no-shows to support human reminder-workload planning. It does not estimate the effect of reminders, identify patients for outreach, or provide clinical advice.

## Run locally

Python 3.11 or later is required. The environment used for the recorded experiment is Python 3.14; exact dependency versions are in `requirements-lock.txt`. The demo has no authentication and must only bind to localhost. Do not use real patient data.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-lock.txt
.venv/bin/pip install -e '.[dev]'
.venv/bin/python -m clinicops --output demo-output --seed 42
.venv/bin/streamlit run app.py --server.address 127.0.0.1
```

Open the local URL printed by Streamlit. The interface defaults to Spanish and a light theme; use the language selector at the top to switch between Spanish and English. The dashboard generates the same synthetic dataset in memory; the CLI separately saves synthetic data, metadata, DuckDB tables and evaluation CSVs under `demo-output/`. The dashboard forecasts are retrospective, held-out demonstrations at a simulated prior-day noon cutoff, not live predictions for a connected facility. No external service or LLM is required.

```bash
.venv/bin/pytest -q
.venv/bin/ruff check clinicops app.py tests
.venv/bin/ruff format --check clinicops app.py tests
.venv/bin/mypy clinicops --ignore-missing-imports
```

## Interpretation

Historical outcome rates describe the resolved synthetic bookings active at noon on the preceding day. Utilization is booked minutes divided by available assigned professional and room session minutes at that snapshot. The empirical interval has nominal 80% coverage, not a coverage guarantee. Baseline and alternative model comparisons use a chronological split and synthetic data; the results provide no evidence of real-world effectiveness or business impact. Capacity does not measure unmet demand.

Read the [synthetic dataset and dictionary](docs/design/synthetic-data.md), [evaluation report](docs/design/model-evaluation.md), [proposed architecture](docs/adr/0001-mvp-architecture.md), [forecast methodology](docs/adr/0002-forecast-evaluation.md), and [approved specification](specs/spec001-appointment-attendance-capacity.md). The project has not been deployed at or endorsed by a healthcare organization. Future real-data integration requires a separately authorized security, privacy, access-control and validation effort; no regulatory compliance is claimed.

## Current limitations

The generator uses simple independent distributions and a constrained rescheduling rule; it is not calibrated to a real center. It has no variable duration, seasonality, room-specific downtime or real demand data. Availability is assumed to be known at the snapshot. The application is local and single-user; its forecasts are retrospective examples, with no live ingestion, automated outreach or decision automation. Simulation, optimization, laboratory and conversational features are later candidates, not part of this MVP.
