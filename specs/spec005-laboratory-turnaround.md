# spec005 — Laboratory processing and result availability

| Field | Value |
| --- | --- |
| **Status** | Done (2026-12-29) — approved 2026-12-28 |
| **Date** | 2026-12-28 |
| **Branch** | `spec/005-laboratory-turnaround` |
| **Depends on** | spec004 |
| **Constitution** | Compliant; owner verified locally |

## Context and problem

The owner requested an increment for laboratory processing and delivery times. The laboratory manager needs to identify which stages contribute to delay and compare operational improvements, distinguishing internally processed and externally referred analyses. In the fictional center some analyses are processed on site and others referred externally (`docs/discovery/initial-discovery.md`). These are fictional assumptions, not observations from a real facility.

The current spec004 simulation ends at collection and produces synthetic events and aggregate outputs without persisting laboratory datasets (`clinicops/laboratory.py`, `docs/design/laboratory-methodology.md`). It does not model analysis types, processing, transport or result availability. There is no observed processing baseline or demonstrated operational improvement.

The owner defined the end of this increment's measured process as the result becoming **available at the center**. This does not establish that a patient or professional received or viewed it. All other recommended operational defaults below are synthetic assumptions proposed for owner review, not known facts or validated facility requirements.

## Goals and non-goals

Provide a reproducible, bounded synthetic simulation from collection completion to result availability at the center. Measure elapsed time by stage and separately for internal and externally referred analyses; compare the standard referral pickup schedule with one additional morning pickup. Show concise decision cards, detailed distributions, sample counts, uncertainty and operational trade-offs in the bilingual dashboard through FastAPI. Preserve spec004's existing behavior.

Exclude clinical interpretation, diagnosis, treatment, individual patient decisions, test values, actual delivery to or acknowledgement by a recipient, automated notification, real patient data, real-world laboratory or courier integration, inventory management, cost estimation and any regulatory or real-world effectiveness claim. This first scenario does not change internal processing capacity or optimize staff schedules.

## Requirements and acceptance criteria

- **R1 — Synthetic cohort and lineage.** WHEN an experiment is requested, THE SYSTEM MUST construct a versioned synthetic cohort linked to completed spec004 baseline collection events. Use the usual collection policy, without the extra-collection-position scenario; do not change existing spec004 calculations or response contracts. The default cohort comprises samples whose collection finishes within a 30-calendar-day half-open window in the fictional center's timezone. Create exactly one synthetic analysis per collection, using a stable synthetic `(day, sequence)` key internally; return aggregate data only. Default seed 42 and 30 independently derived paired replications; bound seed to 0–2147483647, days and replications to 1–30, and dates so history and follow-up cannot overflow. `test_turnaround_lineage` verifies deterministic events, version/configuration, stable unique keys, cohort boundaries, seed variation and no patient identifiers in the API response.
- **R2 — Routes and temporal integrity.** WHEN an analysis is generated, THE SYSTEM MUST assign a fictional operational category and route: 70% routine/on-site and 30% referred, independently using per-analysis seeded draws. Both are fictional categories, not claims about real test catalogues or observed proportions. On-site events comprise collection completion, internal queue entry, processing start and completion, and availability at processing completion. Referred events comprise collection completion, dispatch queue entry, dispatch, external processing completion and simulated result return/availability. `test_turnaround_event_order` verifies all milestone ordering, route labels, stable ties, closed-day behavior and that incomplete events never become completed results.
- **R3 — Metrics and completeness.** WHEN reporting turnaround, THE SYSTEM MUST measure elapsed clock hours from collection completion to availability at the center. Break it into route-specific, mutually exclusive elapsed stages: on-site queue wait and processing; referral dispatch wait, external processing and return. Report the number in the original collection cohort, completed count and censored count per route. Complete cases contribute to median and 90th percentile using linear interpolation; censored cases remain in cohort counts and do not contribute to completed-only percentiles. Follow each cohort until 14 calendar days after the exclusive cohort end; unresolved cases are explicitly censored at that cutoff. Empty groups and unavailable statistics are null, not zero. `test_turnaround_metrics` checks hand-calculated stage totals, percentiles, cohort counts, censoring, weekend crossings and zero/empty cases. Label all values synthetic and distinguish elapsed hours from business hours.
- **R4 — Baseline and intervention.** WHEN comparing scenarios, THE SYSTEM MUST use the same generated collections, route assignments and per-analysis durations in each paired run. Baseline referral departures occur once each weekday at 15:00; the alternative adds an 11:00 departure while retaining 15:00. A sample ready exactly at departure is eligible; later samples wait for the next departure. Both have unlimited modeled pickup capacity; there are no holiday exceptions. The extra pickup is feasible only when the user marks a courier available; otherwise return the baseline and an infeasible alternative without numeric alternative/difference results or an actionable claim. Count modeled departures and samples dispatched, including the incremental departure count; no actual cost or contract is assumed. `test_turnaround_dispatch` covers exact-time boundaries, weekend rollovers, identical paired inputs, unchanged on-site outputs, feasibility and the additional departure count.
- **R5 — Internal processing and external assumptions.** WHEN modeling processing, THE SYSTEM MUST apply a documented, versioned synthetic configuration. Recommended defaults: on-site two identical positions, FIFO by collection completion then stable synthetic key, available weekdays 08:00–18:00; a job that starts before closing may finish afterward without interruption, and no new job starts at or after closing. On-site durations are independent triangular draws of 10/20/35 minutes (minimum/mode/maximum). Referred external processing is an independent triangular draw of 16/20/24 elapsed hours from dispatch, with no modeled external queue; return of the result to the center is assumed to take two additional elapsed hours, at any time. Collection, machine and courier holidays, external capacity and administrative validation are not modeled. Draw route and duration by stable per-analysis random streams so an intervention cannot change the inputs merely by changing event order. `test_turnaround_processing` verifies FIFO, two-position contention, overnight/weekend boundaries, post-closing completion, deterministic draws and the route-specific assumptions.
- **R6 — Comparison and uncertainty.** WHEN results are presented, THE SYSTEM MUST report baseline, alternative and paired alternative-minus-baseline difference for each route's turnaround median and p90, route-stage average elapsed times, completion/censoring counts and dispatch workload. Show the mean and empirical 5th–95th percentile range of valid replication-level results and the number of contributing replications. Label the range as synthetic simulation variability, not a confidence interval or a guarantee; paired differences use only replications with both values available. No target or service-level threshold is asserted. `test_turnaround_comparison` verifies paired aggregation, zero/null cases, repeatability and input bounds, and that scenario results are not described as real-world evidence.
- **R7 — API and dashboard.** WHEN the manager runs the comparison, THE SYSTEM MUST call a bounded versioned FastAPI endpoint and show concise Spanish/English decision cards above accessible detailed results. Show the selected scenario, feasibility, route-specific turnaround and stage breakdown, censoring/sample counts, simulated variability, dispatch workload, seed, version, cohort/follow-up periods, assumptions and limitations. Preserve spec004's interface and results; avoid stale data on changed inputs, pending requests and failures. The interface must say results are available at the center, not delivered to patients. `test_turnaround_api_contract` and `turnaround_dashboard_parity` verify numerical API/UI parity, both routes, feasibility, censored/empty cases, loading/errors, localization, keyboard accessibility and narrow-screen behavior.

## Design and decisions

- **D1 — Explicit event simulation:** A descriptive synthetic dataset alone can summarize assumptions but does not test queues or alternate pickups. A bounded discrete-event model can represent on-site contention and scheduled departures and can be compared with deterministic hand calculations. Reuse or extend the spec004 event-engine approach only where its boundaries remain testable; document alternatives and any new dependency in an ADR. No streaming, agents, paid services or external partner integration.
- **D2 — Cohort adapter:** Use the existing spec004 usual-capacity synthetic collection model through an explicit internal adapter; carry the synthetic calendar day and stable sequence through to analysis events without adding patient identifiers. The existing generator may require a documented public internal boundary because its current API returns aggregates. Do not assume individual events are persisted. Any architecture change beyond a local in-memory adapter requires review and amendment.
- **D3 — Result boundary:** Availability is the time the fictional center receives or generates the result. Actual delivery and receipt are out of scope. Time is elapsed, including nights and weekends; no clinical verification or approval process is modeled.
- **D4 — Counterfactual:** Compare an additional morning departure only for the referral route. Internal processing provides stage visibility and a stable comparison, but no internal-capacity intervention is claimed. Physical courier availability is a fictional user-provided assumption; unlimited modeled capacity and unknown costs limit feasibility claims.
- **D5 — Data and deployment:** Keep numeric results in deterministic Python services behind FastAPI; use bounded in-memory execution and no new database schema or dataset persistence in this increment. Keep operational providers separable so authorized external data can be considered in a future initiative.

## Risks and reversal

Synthetic route proportions, service durations, schedules and correlation assumptions are not real observations. The model omits processing failures, reruns, clinical validation, courier capacity, holidays and administrative work; it cannot establish real-world turnaround or prove that an intervention is feasible. A 14-day follow-up can censor backlog; report it instead of hiding it. Bounded request sizes and replication limits reduce operational load; measure actual execution time rather than inventing benchmarks. Isolate new functions and API/UI entry points so the feature can be disabled without modifying or deleting existing datasets.

## Tasks

- [x] **T1:** Establish the collection-event adapter and versioned synthetic analysis/route configuration; document statistical assumptions and alternative designs → R1, R2, R5.
- [x] **T2:** Implement and verify on-site queues, referral schedules, availability, cohort/follow-up censoring and deterministic edge cases → R2–R5.
- [x] **T3:** Implement paired replications, aggregate stage/turnaround metrics, uncertainty and feasibility → R3–R6.
- [x] **T4:** Add validated bounded FastAPI contract and bilingual responsive dashboard with concise cards and detailed results → R6, R7.
- [x] **T5:** Run unit, deterministic, API, integration, browser, accessibility and regression tests; document reproducibility, assumptions and observed evidence → R1–R7.

## Traceability

| Requirement | Tasks | Planned test/evidence | Commit |
| --- | --- | --- | --- |
| R1 | T1, T5 | `test_turnaround_lineage` | 8dd4367 |
| R2 | T1, T2, T5 | `test_turnaround_event_order` | 8dd4367 |
| R3 | T2, T3, T5 | `test_turnaround_metrics` | 8dd4367 |
| R4 | T2, T3, T5 | `test_turnaround_dispatch` | 8dd4367 |
| R5 | T1, T2, T5 | `test_turnaround_processing` | 8dd4367 |
| R6 | T3, T4, T5 | `test_turnaround_comparison` | 8dd4367 |
| R7 | T4, T5 | `test_turnaround_api_contract`, `turnaround_dashboard_parity` | 8dd4367 |

## Verification evidence

2026-12-28, uncommitted working tree based on `5fd8139`:

- Backend: Ruff check and formatting and mypy passed; `.venv/bin/pytest -q` → `57 passed, 1 warning in 159.03s`. The warning is the existing Starlette TestClient deprecation. After adding paired-input, departure and percentile assertions, the targeted laboratory suites → `13 passed, 1 warning in 4.23s`.
- Frontend lint, formatting, typecheck, unit tests (`8 passed`) and build passed. Browser regression → `16 passed (1.5m)`; after adding a mobile table hint and keyboard interaction to the test, targeted turnaround browser tests → `2 passed (13.3s)` and keyboard parity → `1 passed (8.9s)`.
- Local desktop at 1440px and mobile at 375px were visually inspected; neither had horizontal page overflow. One local default synthetic comparison with 30 replications took 4.20 seconds; this is an observation in this environment, not a performance guarantee.
- The synthetic collection history crosses into the cohort where applicable; processing queues start empty at the cohort boundary and this is documented as a limitation. The API exposes aggregate results only.
- Results reflect synthetic model assumptions, not a real facility or demonstrated real-world benefit. Owner confirmed local review on 2026-12-29.

## Amendments and open questions

- **Owner decisions (2026-12-28):** Identify where turnaround accumulates and compare operational improvements, distinguishing local and referred analyses. Stop the measured process when the result becomes available at the center; do not imply actual delivery to a recipient.
- **Recommended defaults for review (2026-12-28):** In response to the owner's instruction to proceed with recommended choices, the cohort boundary, 70/30 synthetic route mix, stage definitions, capacity and duration distributions, weekday pickup schedule and additional 11:00 pickup, follow-up and uncertainty method above are proposed. They are illustrative assumptions, not observed facility facts.
- **Q1 — Resolved:** Owner approved the documented synthetic scope and requested implementation. The owner confirmed local verification on 2026-12-29.
- **2026-12-28 — Cohort boundary clarification:** Include eligible completions generated by the 28-day synthetic collection history when they cross into the requested cohort period. Processing queues start empty at the period boundary; earlier processing backlog is not simulated and is documented as a limitation. This keeps the approved completion-based cohort boundary while making the warm-up assumption explicit.

**Pre-closure verification (2026-12-29):** The owner confirmed local testing. `.venv/bin/pytest -q` reported `57 passed, 1 warning in 189.88s`; Ruff lint/format and mypy passed. The warning is the existing Starlette TestClient deprecation. Frontend lint, formatting, typecheck, unit tests (`8 passed`), build and browser suite (`16 passed (2.2m)`) passed. The SDD validator reported non-blocking warnings for English `Status` headers.
