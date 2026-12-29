# spec006 — Specialty appointment-volume forecasting

| Field | Value |
| --- | --- |
| **Status** | Done — 2026-12-29 |
| **Date** | 2026-12-29 |
| **Branch** | `spec/006-specialty-booking-forecast` |
| **Depends on** | spec001–spec003 |
| **Constitution** | Compliant; verification evidence below |

## Context and problem

The owner selected specialty-level demand forecasting to support capacity planning. The existing synthetic records describe booked appointments and assigned sessions, not requests that could not be booked or patients who never requested a slot. Booked appointment volume is capacity-constrained and is a proxy for recorded bookings, not an estimate of total or unmet demand. No real facility need or commercial effect has been established.

Read-only measurement on 2026-12-29 using `GenerationConfig(seed=42)`, generator 0.2.0 and `daily_metrics`: the default synthetic data spans 2024-01-01 to 2025-06-30 and contains 21,888 appointment records, 1,564 specialty-day rows, 21,207 bookings in preceding-day-noon snapshots and four modeled specialties. There are 78 complete Monday–Sunday calendar weeks within the dataset bounds; two specialty-day rows have zero bookings. These describe this synthetic seed and are not model results. The current no-show forecast is a separate one-day-ahead estimate conditioned on a frozen booking cohort; this increment would forecast booking volume rather than no-shows.

## Goals and non-goals

Give the operations manager a reproducible, retrospective forecast of future booked volume by specialty, with current bookings known at the forecast cutoff, a baseline, uncertainty and transparent temporal evaluation. Provide a concise API-backed bilingual dashboard to support human capacity planning.

Do not claim to forecast unmet demand or predict individual patients; infer hiring needs or future room capacity without separately timestamped capacity data; automate staffing, scheduling or outreach; introduce real data, clinical decisions or claims of real-world effectiveness. Do not silently alter existing noon-cohort, no-show or capacity metrics. Laboratory and radiology workflows are outside the current four consultation specialties.

## Requirements and acceptance criteria

The owner selected the recommended weekly planning horizon and requested recommended options for the remaining design choices. The owner approved the specification on 2026-12-29.

- **R1 — Decision and estimand.** WHEN forecasting a target week, THE SYSTEM MUST estimate the number of appointments by specialty that will be active at each appointment day's preceding-calendar-day noon, summed over Monday–Sunday. The issue time is 00:00 local time on the Monday seven calendar days before the target week starts. Label it as a forecast of booked volume, not total, requested or unmet demand. `test_weekly_booking_target` verifies the sum, date boundaries, local timezone, cancellations/reschedules at the respective noon cutoffs and zero-activity days against independent examples.
- **R2 — Point-in-time inputs.** WHEN generating a forecast at its issue time, THE SYSTEM MUST include only booking creations and status changes known by that instant. Scheduled-week bookings active at issue may be shown as context, not added to a future forecast as though disjoint. Do not use target-week outcomes, future cancellations, generated absence flags or unversioned future capacity as inputs. Historical training labels may be used only after every component cutoff is in the past at model issue time. `test_booking_forecast_asof` mutates future bookings, events and outcome fields and verifies unchanged inputs/predictions, with inclusive timestamp-boundary cases.
- **R3 — Baseline and alternative.** WHEN evaluating candidate models, THE SYSTEM MUST compare a simple historical weekly baseline against at least one transparent statistical or ML alternative using the same targets and the same information available at each issue time. The baseline is the median of the previous four fully observed specialty-weeks available at issue; the alternative is a regularized Poisson count model using issue-time active bookings and specialty, with model simplicity documented. Weeks outside the dataset are missing, never zero. `test_forecast_baselines` verifies a hand-calculated baseline, insufficient-history behavior and reproducibility. Require four fully observed prior weeks for the baseline and at least eight eligible training weeks per specialty for the alternative; return unavailable with a reason when the requirement is not met.
- **R4 — Chronological evaluation.** WHEN selecting a model or interval method, THE SYSTEM MUST use earlier training and calibration periods and an untouched later test period. Evaluate rolling forecast origins without future labels, with explicit gaps where needed for seven-day-ahead issue times. Use this seed-42 split: target weeks through 2024-12-08 for training; 2024-12-16 through 2025-03-16 for calibration; 2025-03-24 through 2025-06-29 for final test. Exclude intervening target weeks 2024-12-09 and 2025-03-17 as fitting and scoring examples so their labels cannot cross the next period's first issue time. They may enter a later rolling baseline only when their complete labels are already known at that later issue time. Verify date and label-availability boundaries mechanically rather than assuming calendar separation is sufficient. Report specialty-week sample counts, mean absolute error and signed error by specialty for each candidate and the selected method; avoid MAPE when actual values are zero. `test_temporal_forecast_evaluation` verifies splits, zero targets, no selection on test and explicit unavailable states.
- **R5 — Uncertainty.** WHEN a forecast is available, THE SYSTEM MUST show an empirically calibrated interval, nominal coverage and actual held-out coverage and width, alongside sample sizes. Use the 10th and 90th percentiles of selected-model calibration residuals per specialty for a nominal 80% interval; require at least eight valid calibration weeks for that specialty and show unavailable otherwise. Calibration results must already be known at the target issue; values are nonnegative and are not clipped to an unknown future capacity. Suppress estimates or intervals when predeclared minimum history is not met; report the reason. `test_booking_forecast_intervals` covers calibration-only inputs, nonnegative bounds, sparse data, zero values and observed coverage. Nominal coverage is not a guarantee.
- **R6 — API and interface.** WHEN an authorized local user opens the new planning view, THE SYSTEM MUST access numerical forecasts through FastAPI, show specialty, issue time, target week, currently booked count, prediction, interval, model provenance and synthetic-data limitations, plus accessible details of evaluation and a concise summary. Present future capacity only if its availability is known at issue or explicitly labeled as an assumption; the existing stored future absence flag has no availability timestamp and cannot be presented as known. `test_booking_forecast_api` and `weekly_forecast_dashboard` check numerical parity, localization, stale/loading/error handling, keyboard accessibility and mobile layout. No patient identifiers or patient-level rankings are returned.
- **R7 — Reproducibility and safety.** WHEN generating data or experiments, THE SYSTEM MUST record dataset identity, generator/model configuration, exact split/cutoffs, model version and random seeds; enforce bounded requests and document experimental limitations. `test_booking_forecast_reproducibility` verifies matching configuration outputs, invalid input rejection and preservation of existing APIs and calculations. Synthetic results must not be described as evidence of real-world impact.

## Design and decisions

- **D1 — Target:** Bookings active at the existing per-day noon snapshots provide a consistent observable target; alternatives include completed visits or booking requests. Completed visits mix attendance and no-shows, while booking requests/unmet demand are not recorded. A future request-level demand model would need a separately specified synthetic event source.
- **D2 — Data timing:** Reconstruct issue-time snapshots from `created_at` and time-stamped cancellation/rescheduling events. Avoid relying on absence flags or outcomes without a known as-of timestamp. A historical dataset generated retrospectively is only a demonstration of point-in-time evaluation; it is not live forecasting.
- **D3 — Alternatives:** Compare the simple rolling historical baseline with a regularized count model. More complex forecasting stacks, orchestration, streaming and paid services are not justified without evidence. Record the final choices and alternatives in an ADR; retain the baseline if calibration does not show meaningful improvement. The current generator uses independent booking behavior, fixed hours and no seasonality; report this limited realism and do not tune data to make a model look accurate.
- **D4 — Integration:** Preserve the modular monolith and make predictions via a bounded versioned API. Use existing synthetic dataset version/seed metadata and add no persistence schema or generator changes unless an approved amendment requires them. Keep the current no-show forecast separate. The initial demonstration may operate retrospectively on completed synthetic weeks only.
- **D5 — Presentation:** Use concise summary cards plus an accessible table/chart and clear observation/forecast labels. Underlying values must be calculated by the API/model service, not invented or recomputed by an LLM. Use an animated Apache ECharts line chart for observed and forecast test-period weekly values by selected specialty, with a table containing the same values and reduced-motion support; clearly distinguish observations from forecasts.

## Risks and reversal

A booking series cannot measure suppressed demand, rejected requests or potential demand above capacity. The synthetic generator has static schedules and limited variation; evaluation may favor simple models and is not evidence of clinical or commercial effectiveness. Leakage can occur if snapshots use later cancellations, outcomes or a label unavailable at issue; use event-time filters, gaps and mutation tests. Forecast intervals may be poorly calibrated for small samples; report observed coverage and suppress unsupported estimates. Disable the isolated feature without deleting datasets or changing the existing no-show workflow.

## Tasks

- [x] **T1:** Confirm horizon, operational decision and measurable acceptance criteria; document point-in-time cohort and boundary fixtures → R1, R2.
- [x] **T2:** Specify and implement reproducible issue-time snapshots and future-target construction with leakage tests → R1, R2, R7.
- [x] **T3:** Compare baseline and alternative with chronological train/calibration/test splits; document experiments and assumptions → R3–R5, R7.
- [x] **T4:** Add bounded API and bilingual planning interface with summary and evaluation → R6, R7.
- [x] **T5:** Run unit, integration, model, API and accessibility/browser regression checks; document real evidence and limitations → R1–R7.

## Traceability

| Requirement | Tasks | Planned test/evidence | Commit |
| --- | --- | --- | --- |
| R1 | T1, T2, T5 | `test_weekly_booking_target` | b861d55 |
| R2 | T1, T2, T5 | `test_booking_forecast_asof` | b861d55 |
| R3 | T3, T5 | `test_forecast_baselines` | b861d55 |
| R4 | T3, T5 | `test_temporal_forecast_evaluation` | b861d55 |
| R5 | T3, T5 | `test_booking_forecast_intervals` | b861d55 |
| R6 | T4, T5 | `test_booking_forecast_api`, `weekly_forecast_dashboard` | b861d55 |
| R7 | T2–T5 | `test_booking_forecast_reproducibility` | b861d55 |

## Verification evidence

On 2026-12-29, on the uncommitted implementation tree based on `4a7446a`:

- `.venv/bin/pytest -q`: 64 passed in 160.94 seconds, with one Starlette TestClient/httpx deprecation warning. The backend suite includes the seven named spec006 checks above and existing integration and regression tests.
- `.venv/bin/ruff check clinicops app.py tests migrations`, `.venv/bin/ruff format --check clinicops app.py tests migrations`, and `.venv/bin/mypy clinicops --ignore-missing-imports`: passed.
- Frontend `npm run lint`, `npm run format:check`, `npm run typecheck`, `npm test`, and `npm run build`: passed; 10 unit tests passed.
- Frontend `npm run test:e2e`: 18 passed, including `weekly_forecast_dashboard` and `weekly_forecast_loading_and_unavailable`, mobile overflow, keyboard use, automated accessibility checks, API parity and language preservation. A live local browser also loaded the weekly view through the API.
- Seed 42: the alternative was selected on 52 calibration specialty-weeks (pooled MAE 2.84 versus 5.68 for the baseline). The [evaluation report](../docs/design/weekly-booking-forecast.md) records per-specialty held-out errors, sample sizes and observed coverage, including coverage below the nominal 80% for several specialties. These are synthetic observations, not real-world performance claims.
- SDD validator exited successfully without strict mode. It warns that all six English-language specs use `Status` rather than the validator's expected `Estado` header; the warning is nonblocking and reflects the repository's English-artifact convention.
- Closure verification on 2026-12-29: backend `pytest -q` passed 64 tests in 168.92 seconds with the same deprecation warning; frontend Playwright passed 18 tests, and lint, format, type checking, 10 unit tests and build passed.

On 2026-12-29, the owner reported that the implemented functionality works during local review and authorized closure. Implementation commit: `b861d55`; merge: `36dd2ac`.

## Amendments and open questions

- **2026-12-29 — Owner decisions:** The owner selected specialty-level demand forecasting and instructed proceeding with recommended choices. Use weekly booked-volume forecasting for the following week as a capacity-planning aid, while explicitly stating that total and unmet demand are unobserved. The owner makes staffing decisions.
- **Recommended model-selection details for review:** Fit the alternative only on eligible training examples whose labels were fully known by the first calibration issue; exclude weeks with fewer than four preceding fully observed in-dataset weeks. Select one global candidate using pooled calibration MAE on specialty-weeks for which both candidates have valid predictions; ties select the baseline. If no comparable calibration examples exist, report the comparison unavailable and use the baseline only where its own history is sufficient. Keep candidate selection and residual calibration fixed for the final test. For later rolling origins, prior test-week labels may enter the rolling baseline only after becoming observable, never model selection or interval calibration. If a selected alternative is unavailable for a specialty with fewer than eight eligible training weeks, report the condition and use the baseline if its four-week requirement is met; otherwise show unavailable.
- **Q1 — Resolved 2026-12-29:** The owner approved the specification and its documented evaluation conventions for implementation.
