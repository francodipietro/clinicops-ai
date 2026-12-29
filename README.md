# ClinicOps AI

An independent, open-source portfolio demonstration of outpatient operations analytics using **synthetic data only**. The MVP explores appointment attendance and assigned consultation capacity, and estimates aggregate no-shows to support human reminder-workload planning. It does not estimate the effect of reminders, identify patients for outreach, or provide clinical advice.

## Run locally

Python 3.11 or later, Node.js 24 and a local PostgreSQL server are required. The tested environment uses Python 3.14, Docker and Docker Compose; exact Python and frontend dependency versions are locked in `requirements-lock.txt` and `frontend/package-lock.json`. The demo is unauthenticated and binds to localhost. Do not use real patient data.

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
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite, normally `http://127.0.0.1:5173`. The API schema is available at `http://127.0.0.1:8000/docs`. The dashboard defaults to Spanish and a light theme; the upper-right three-dot settings menu switches between Spanish and English. Set `VITE_DEFAULT_LANGUAGE=en` before starting Vite or building the frontend to configure English as the default; a language selected during the browser session takes precedence. The dashboard obtains operational data through the API, which stores and reuses synthetic datasets in PostgreSQL. Changing the seed explicitly creates or reuses a dataset; a local configurable 20-dataset limit prevents unlimited creation, and no automatic deletion occurs.

The default development URL is `postgresql://clinicops:clinicops_local_only@127.0.0.1:55432/clinicops`. Override it with `CLINICOPS_DATABASE_URL` to use another compatible local server. `CLINICOPS_API_URL` defaults to `http://127.0.0.1:8000/api/v1`; `CLINICOPS_MAX_DATASETS` defaults to 20. These are local demo settings, not production credentials. Run migrations before starting the API. The application has no live healthcare integration and needs no LLM subscription.

The previous `python -m clinicops --output demo-output --seed 42` command remains available as a legacy reproducibility export to DuckDB, JSON and CSV; it is not the API's runtime database. No existing exports are deleted. See [database setup and recovery](docs/design/postgres-operations.md).

The **Laboratory** view compares synthetic collection waits with and without a two-hour position staffed by a reassigned administrative employee. Summary cards show the modeled feasibility, mean change in median wait for each arrival group and administrative hours lost; detailed results include variability, staff overtime and assumptions. The comparison uses the API and does not persist laboratory scenarios. See the [laboratory methodology](docs/design/laboratory-methodology.md) for queue rules, fictional distributions, reproducibility and limitations. The processing and results tab also compares a synthetic additional referral pickup and shows elapsed time from collection completion to result availability at the center; see the [turnaround methodology](docs/design/laboratory-turnaround.md) and [API contract](docs/design/laboratory-turnaround-api.md).

The **Weekly bookings** view compares retrospective specialty booking forecasts with observed synthetic bookings, alongside the bookings already known when each forecast was issued, uncertainty intervals and evaluation against a historical baseline. It forecasts booked volume, not total or unmet demand; known bookings are already included in the forecast. Select a dataset seed in the overview. See the [methodology and evaluation](docs/design/weekly-booking-forecast.md), [API contract](docs/design/weekly-booking-forecast-api.md) and [decision record](docs/adr/0007-specialty-booking-forecast.md).

```bash
.venv/bin/pytest -q
.venv/bin/ruff check clinicops app.py tests migrations
.venv/bin/ruff format --check clinicops app.py tests migrations
.venv/bin/mypy clinicops --ignore-missing-imports
cd frontend
npm ci
PLAYWRIGHT_SKIP_BROWSER_GC=1 npx playwright install chromium
npm run lint
npm run format:check
npm run typecheck
npm test
npm run build
npm run test:e2e
```

The backend integration suite and frontend browser suite require Docker and each creates a dedicated disposable PostgreSQL container, separate from the development volume. They do not delete existing databases or volumes. The browser suite also requires Chromium; the install command above preserves other cached Playwright browsers.

For a rollback to the earlier interface, run `.venv/bin/streamlit run app.py --server.address 127.0.0.1` while the same API and database are running. This does not alter PostgreSQL data.

## Interpretation

Historical outcome rates describe the resolved synthetic bookings active at noon on the preceding day. Utilization is booked minutes divided by available assigned professional and room session minutes at that snapshot. The empirical interval has nominal 80% coverage, not a coverage guarantee. Baseline and alternative model comparisons use a chronological split and synthetic data; the results provide no evidence of real-world effectiveness or business impact. Capacity does not measure unmet demand.

![Synthetic operations dashboard in Spanish](docs/media/dashboard-es.png)

Read the [synthetic dataset and dictionary](docs/design/synthetic-data.md), [evaluation report](docs/design/model-evaluation.md), [architecture](docs/architecture.md), [forecast methodology](docs/adr/0002-forecast-evaluation.md), and [approved specification](specs/spec001-appointment-attendance-capacity.md). The project has not been deployed at or endorsed by a healthcare organization. Future real-data integration requires a separately authorized security, privacy, access-control and validation effort; no regulatory compliance is claimed.

## Current limitations

The appointment generator uses simple independent distributions and a constrained rescheduling rule; it is not calibrated to a real center. It has no variable duration, seasonality, room-specific downtime or real demand data. Availability is assumed to be known at the snapshot. The synthetic laboratory collection model does not estimate administrative delays and assumes collection durations are known when deciding whether the additional position can begin work. The application is local and single-user; its forecasts are retrospective examples, with no live ingestion, automated outreach or decision automation. Optimization and conversational features are later candidates.
