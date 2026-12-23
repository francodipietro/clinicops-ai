# spec001 — Appointment attendance and specialty capacity MVP

| Field | Value |
| --- | --- |
| **Status** | Done (2026-12-23) — implemented in 44e23f9, merged in f702ad9 |
| **Date** | 2026-12-22 |
| **Branch** | `spec/001-appointment-attendance-capacity` |
| **Depends on** | None |
| **Constitution** | Compliant in intent; verification pending |

## Context and problem

The project owner selected appointment attendance and specialty capacity for an independent synthetic-data portfolio MVP. The administrative coordinator needs aggregate expected no-show counts, booked counts and uncertainty by specialty and date to plan reminder workload; staffing remains a human decision. The operations manager needs capacity context. These are hypotheses, not measured needs of a real facility. As inspected on 2026-12-22, the initial repository has no application, dataset or operational measurements (`README.md`); consequently there is no measured existing product baseline. The facility, personas, workflows and improvement opportunities require validation; see [discovery](../docs/discovery/initial-discovery.md).

## Goals and non-goals

Deliver a reproducible end-to-end demonstration: synthetic scheduling and attendance data; transparent historical attendance and capacity measures; temporally evaluated aggregate no-show prediction; and an actionable interface. Preserve enough source and processing boundaries to accommodate a future authorized provider without claiming real-data readiness.

Exclude clinical decisions, patient-level ranking or displayed patient predictions, causal claims about reminders, automatic outreach or staffing, real data, claims of unmet demand inferred from bookings alone, lab processes, simulation, optimization and conversational AI. No LLM or paid service is needed for this slice. Financial impact and real-world model effectiveness are not established by synthetic results.

## Requirements and acceptance criteria

Acceptance test names identify tests to be implemented; no command or passing result is claimed. The assumptions below were selected under the owner’s instruction to use recommended options and approved on 2026-12-22. Each test exercises the public behavior, not merely the implementation.

- **R1 — Reproducible synthetic source.** WHEN a user requests a dataset with the same versioned configuration, seed and declared generation version, THE SYSTEM MUST reproduce the same logical records and metadata. **Acceptance:** `test_seeded_generation_reproduces_records_and_metadata` verifies equality and that a different seed changes at least one stochastic record; the generator assumptions, distributions, dependency structure and limitations are documented.
- **R2 — Integrity.** WHEN generated appointment and schedule records are validated, THE SYSTEM MUST reject records that violate documented identifiers, references, temporal ordering or resource availability rules. **Acceptance:** `test_dataset_integrity_and_invalid_records` checks generated records and deliberately invalid references, chronology and resource conflicts. Professional sessions have advance room assignments; overlapping room or professional assignments are invalid. The fictional scheduling rules are specified in D8.
- **R3 — Provenance.** WHEN a dataset or derived result is presented, THE SYSTEM MUST identify its synthetic origin and reproducibility metadata. **Acceptance:** `test_seeded_generation_reproduces_records_and_metadata`, `test_reproducible_demo_workflow` verifies dataset version, configuration, seed and generation version are available alongside results.
- **R4 — Attendance analytics.** WHEN a user selects a specialty and date range, THE SYSTEM MUST display booked counts and historical attendance, no-show and cancellation measures using documented eligible populations and time windows. **Acceptance:** `test_attendance_and_capacity_hand_calculated`, `test_unresolved_outcome_is_not_in_historical_rate_denominator` compares each count, rate, zero-denominator result and status boundary with independently hand-calculated fixtures; the status and cohort definitions are in D8; later cancellations and reschedules are separate from no-shows.
- **R5 — Capacity analytics.** WHEN a user selects a specialty and date range, THE SYSTEM MUST display scheduled capacity and booked utilization in consultation minutes, comparing booked minutes with professional availability after recorded absences and subject to consultation-room availability. **Acceptance:** `test_attendance_and_capacity_hand_calculated`, `test_capacity_zero_has_unavailable_utilization` covers unused capacity, multiple professionals, unavailability and zero capacity using Q2 definitions; room capacity is not double counted across specialties; bookings are not presented as unmet demand.
- **R6 — Forecast.** WHEN a user requests a specialty and date forecast one day ahead using bookings known at 12:00 local time on the preceding calendar day, THE SYSTEM MUST present the expected aggregate no-show count, the eligible booked count and a forecast uncertainty interval when sufficient history exists; otherwise THE SYSTEM MUST explain that the estimate or interval is unavailable. **Acceptance:** `test_forecast_aggregate_and_interval` verifies aggregation, bounds, displayed eligible population and missing-data behavior on controlled fixtures, including separate reporting and evaluation of later cancellations and reschedules; the interval and eligibility conventions are in D9.
- **R7 — Feature availability.** WHEN a forecast or evaluation is produced, THE SYSTEM MUST use only information available at its declared forecast cutoff. **Acceptance:** `test_noon_snapshot_freezes_bookings_and_excludes_future_outcome`, `test_future_forecast_excludes_unknown_and_later_outcomes` alters later status and events and verifies forecast inputs and results are unchanged; feature availability is documented. Generation-only latent variables are excluded.
- **R8 — Evaluation.** WHEN a model is evaluated, THE SYSTEM MUST compare it with a documented simple baseline using chronologically separated training and evaluation periods. **Acceptance:** `test_temporal_evaluation_and_baseline` verifies cutoff ordering, no overlap and independent calculation of aggregate error and interval coverage on a known fixture; the report records periods, data version, seed, configuration and limitations. The evaluation and interval conventions are in D9. No performance threshold is implied.
- **R9 — Decision interface.** WHEN a coordinator examines the planning view, THE SYSTEM MUST show booked counts, expected no-shows and uncertainty by specialty and date, distinguish history from forecasts, and explain that users decide reminder staffing. **Acceptance:** `test_planning_view_labels_and_empty_states` checks populated, empty and insufficient-data states and source labels without patient rankings or implied intervention effects.
- **R10 — Reproducible demonstration.** WHEN a user follows the documented local demonstration procedure, THE SYSTEM MUST regenerate the synthetic dataset and reproduce analytics and evaluation results under the declared environment. **Acceptance:** `test_reproducible_demo_workflow` exercises the documented workflow end to end in a clean supported environment and verifies artifacts and provenance; environment and commands will be selected during design.
- **R11 — Boundaries and safeguards.** WHEN data is supplied to analytics or forecasting, THE SYSTEM MUST validate it through a documented source boundary and prevent raw synthetic patient identifiers from appearing in the aggregate planning view. **Acceptance:** `test_dataset_integrity_and_invalid_records`, `test_planning_view_labels_and_empty_states` rejects invalid input and verifies the view exposes no patient identifiers; future real-world integrations require separate authorization and validation.

- **R12 — Interface language.** WHEN a user opens the interface, THE SYSTEM MUST default to Spanish and provide a visible control at the top to switch the complete user-facing interface between Spanish and English. The selected language remains active during interaction in the same session. **Acceptance:** `test_interface_language_switch` verifies the default, switching in both directions, translated navigation, chart and table labels, specialty names, and selection retention.
- **R13 — Light appearance.** WHEN the local interface loads without an explicit user theme selection, THE SYSTEM MUST use a light theme. **Acceptance:** `test_default_light_theme` verifies the Streamlit configuration sets `theme.base` to `light`.

## Design and decisions

- **D1:** Appointment attendance and capacity was selected by the owner over reception waiting or laboratory analytics. It connects a specific planning decision to a narrower synthetic process; it does not establish that this is a real facility's priority.
- **D2:** The owner selected aggregate outreach planning, rather than individual prioritization or capacity-only forecasting. Counts and uncertainty support workload discussion without claiming an intervention effect.
- **D3:** The owner selected scheduled consultation minutes as the capacity unit: compare booked minutes with professional availability after recorded absences, subject to room availability. Rooms are assigned to professional sessions in advance. Count only available, non-overlapping professional and assigned-room minutes for the session specialty; flag conflicting assignments as invalid.
- **D4:** The owner selected a one-day forecast horizon using bookings known at 12:00 local time on the preceding calendar day. The snapshot includes only bookings active at the cutoff; bookings already canceled or rescheduled are excluded. Later cancellations and reschedules remain in the frozen snapshot population and are evaluated and reported separately, not counted as no-shows.
- **D5:** Compare a simple historical baseline with at least one alternative model; retain the simpler method if evidence does not justify complexity. The proposed baseline, alternative and selection procedure are specified in D9.
- **D6:** Propose a local Python modular monolith and batch processing with DuckDB, pandas, scikit-learn and Streamlit; alternatives, limitations and reversal are documented in [ADR 0001](../docs/adr/0001-mvp-architecture.md). The owner approved this design; the local MVP uses the selected technologies.
- **D7:** Synthetic generation and model inputs must be separated, with realistic noise and no generation-only latent variables in features. Document assumptions and assess sensitivity; synthetic accuracy does not establish external validity.
- **D8 — Fictional facility and definitions:** For the demo, use four specialties (general medicine, cardiology, dermatology and pediatrics), eight professionals, four rooms, and weekday 08:00–18:00 local opening hours; schedules, absences and durations are configurable. Use `America/Argentina/Buenos_Aires` as the fictional facility time zone and perform calendar cutoffs in that zone. Each booking fits its assigned professional and room session. An appointment canceled at any time before its scheduled start is a cancellation; a no-show is an appointment neither attended nor canceled before start. A reschedule ends the original booking as rescheduled and creates a new booking; do not double count it as a cancellation or no-show. Unresolved outcomes are excluded from completed historical outcome rates and identified as unresolved. For historical snapshot rates use the same noon cohort: each outcome count divided by the number of resolved noon-snapshot bookings, with an unavailable rate for a zero denominator; report unresolved counts separately. For capacity utilization compare active booked consultation minutes at the selected snapshot against available assigned session minutes for the selected appointment-date range, after recorded professional and room unavailability; use the same cutoff for both, return unavailable when capacity is zero, and expose conflicting inputs instead of silently exceeding capacity. No metric measures unmet demand.
- **D9 — Evaluation:** Use 18 complete months of synthetic history split chronologically into 12 months training, three calibration and three final test months. Compare a smoothed specialty historical-rate baseline with a regularized Poisson count model; select by calibration error and report both on the untouched test. Present nominal 80% empirical residual intervals, bounded by eligible bookings, and disclose their measured coverage, sample sizes and limitations. Suppress a point estimate or interval when fewer than 30 eligible specialty-days are available in the relevant training or calibration period, respectively. [ADR 0002](../docs/adr/0002-forecast-evaluation.md) defines the estimand, metrics and safeguards.
- **D10 — Demo access and validation:** Run locally on localhost with an interface available in Spanish and English, defaulting to Spanish and to the light theme, and exclusively synthetic data. This single-user demo has no authentication and must not be exposed to a network or used with real data. The project owner reviews the fictional persona and workflow assumptions; no actual stakeholder validation is claimed. A real deployment requires separately specified access controls, authorization and validation.

## Risks and reversal

Synthetic regularities can overstate accuracy: use noisy processes, explicit feature timing, temporal holdouts and a baseline. Capacity denominators can mislead: document exclusions and validate fixtures. Forecast uncertainty may be poorly calibrated on sparse specialties: report evaluation sample sizes and withhold unsupported results. Reproducibility may vary by environment: record versions and compare logical records. Avoid patient-level outputs and do not imply reminder effectiveness. The proposed local, modular slice is reversible by disabling the forecast or replacing a provider; any persistent data migration or deployment rollback must be specified when architecture is selected.

## Tasks

- [x] **T1** Review the selected assumptions and update discovery and definitions as needed → R1, R2, R4, R5, R6, R8, R9.
- [x] **T2** Finalize the proposed ADRs and write the data model, feature availability, data dictionary, generation assumptions and KPI definitions → R1–R8, R11.
- [x] **T3** Implement and verify synthetic generation, source validation, integrity and provenance → R1–R3, R11.
- [x] **T4** Implement and verify attendance and capacity calculations against independent fixtures → R4, R5.
- [x] **T5** Implement forecast and baseline, temporal evaluation, uncertainty and leakage tests; document experiment results and limitations → R6–R8.
- [x] **T6** Implement the aggregate decision interface and meaningful empty states; test labels and privacy boundary → R3–R6, R9, R11.
- [x] **T7** Document and run the complete local demonstration and appropriate automated checks; record actual evidence and update README, model report, reproducibility and security documentation → R1–R11.
- [x] **T8** Maintain the SDD context as implementation establishes commands, conventions and constraints; run the SDD specification validator during verification and report compatibility warnings → R10.

- [x] **T9** Translate interface text, charts, table headers and specialty labels; provide a top language selector and configure the default light theme. Update relevant documentation and verify both languages → R12, R13.

## Traceability

| Requirement | Tasks | Test/evidence | Commit |
| --- | --- | --- | --- |
| R1 | T1, T2, T3, T7 | `test_seeded_generation_reproduces_records_and_metadata`, `test_reproducible_demo_workflow` | 44e23f9 |
| R2 | T1, T2, T3, T7 | `test_dataset_integrity_and_invalid_records` | 44e23f9 |
| R3 | T2, T3, T6, T7 | `test_seeded_generation_reproduces_records_and_metadata`, `test_reproducible_demo_workflow` | 44e23f9 |
| R4 | T1, T2, T4, T6, T7 | `test_attendance_and_capacity_hand_calculated`, `test_unresolved_outcome_is_not_in_historical_rate_denominator` | 44e23f9 |
| R5 | T1, T2, T4, T6, T7 | `test_attendance_and_capacity_hand_calculated`, `test_capacity_zero_has_unavailable_utilization` | 44e23f9 |
| R6 | T1, T2, T5, T6, T7 | `test_forecast_aggregate_and_interval` | 44e23f9 |
| R7 | T2, T5, T7 | `test_noon_snapshot_freezes_bookings_and_excludes_future_outcome`, `test_future_forecast_excludes_unknown_and_later_outcomes` | 44e23f9 |
| R8 | T1, T2, T5, T7 | `test_temporal_evaluation_and_baseline` | 44e23f9 |
| R9 | T1, T6, T7 | `test_planning_view_labels_and_empty_states` | 44e23f9 |
| R10 | T7, T8 | `test_reproducible_demo_workflow` | 44e23f9 |
| R11 | T2, T3, T6, T7 | `test_dataset_integrity_and_invalid_records`, `test_planning_view_labels_and_empty_states` | 44e23f9 |
| R12 | T9 | `test_interface_language_switch` | 44e23f9 |
| R13 | T9 | `test_default_light_theme` | 44e23f9 |

## Verification evidence

Verified 2026-12-22 on the uncommitted working tree based on `8a9b7d1`:

- `.venv/bin/pytest -q`: **20 passed in 8.04s**, including generation, integrity, point-in-time behavior, metric fixtures, out-of-sample forecasting, app and reproducible CLI checks.
- `.venv/bin/ruff check clinicops app.py tests`: **All checks passed!**
- `.venv/bin/ruff format --check clinicops app.py tests`: **13 files already formatted.**
- `.venv/bin/mypy clinicops --ignore-missing-imports`: **Success: no issues found in 6 source files.**
- Local Streamlit health endpoint returned `ok`; the interface runs at `http://127.0.0.1:8501`.
- The SDD validator reports a non-blocking warning because it expects Spanish `Estado` while this project requires English `Status`; the spec is present and its status is recorded above.

Verification of the language and light-theme amendment on 2026-12-23: `.venv/bin/pytest -q` reported **22 passed in 9.90s**; Ruff lint and format checks passed; mypy reported **no issues in 7 source files**. The SDD validator continues to report the known English-header warning.

Pre-closure checks on 2026-12-23: `.venv/bin/pytest -q` reported **22 passed in 10.16s**; Ruff lint and format checks passed; mypy reported **no issues in 7 source files**. The SDD validator reported the known non-blocking English-header warning.

The default interface demonstrates synthetic forecasts retrospectively, with a simulated forecast cutoff. It is unauthenticated and local-only; it does not ingest current real-world appointments. No real-world model performance or business impact was measured. The owner reviewed the MVP on 2026-12-23 and accepted it as a good starting point. The owner authorized commit and closure on 2026-12-23; no push or deployment was authorized.

## Amendments and open questions

- **2026-12-23 — Owner review:** The owner reviewed the MVP and accepted it as a good starting point. The owner subsequently authorized commit and closure; no push or deployment was authorized.

- **2026-12-23 — Owner-requested amendment:** Make the interface switchable between Spanish and English with a top control, Spanish as the initial language, and a light default theme. The owner explicitly requested this change; public documentation and technical artifacts remain in professional English. Added R12, R13 and T9.

- **2026-12-22 — Implementation detail:** The chosen architecture is implemented locally; the dashboard uses retrospectively evaluated synthetic dates with a simulated noon cutoff. The forecast service also accepts future synthetic snapshots with unresolved outcomes. No live data integration is included.

- **2026-12-22 — SDD workflow update:** Added T8 for maintaining repository SDD context and running the new specification validator. This is a process amendment; the approved product scope and requirements are unchanged. The validator currently expects Spanish metadata, while project artifacts are required to be in English; its warning must be reported rather than treated as proof the specification lacks a status.

- **Q1 — Resolved by owner:** Forecast one day ahead at 12:00 local time on the preceding calendar day for bookings active at that cutoff. Retain subsequent changes in the snapshot population; report and evaluate cancellations and reschedules separately from no-shows.
- **Q2 — Resolved by owner:** Use professional consultation minutes after recorded absences, constrained by room availability. Assign rooms to professional sessions in advance; count only available, non-overlapping professional and assigned-room minutes in the session specialty and flag conflicts as invalid.
- **Q3 — Resolved by owner instruction:** Use the fictional facility and scheduling assumptions in D8, selected as recommended defaults.
- **Q4 — Resolved by owner instruction:** Use the mutually exclusive outcome and cohort definitions in D8, including separate cancellations and reschedules.
- **Q5 — Resolved by owner instruction:** Use D9 and the proposed forecasting ADR; the thresholds are demonstration conventions, not validated performance targets.
- **Q6 — Resolved by owner instruction:** Use the local, English, synthetic-only demo and owner review in D10; actual stakeholder validation remains future work.
