# spec004 — Laboratory sample-collection waiting

| Field | Value |
| --- | --- |
| **Status** | Implemented, awaiting local verification — approved 2026-12-28 |
| **Date** | 2026-12-28 |
| **Branch** | `spec/004-laboratory-collection-waiting` (proposed) |
| **Depends on** | spec001–spec003 |
| **Constitution** | Checks completed; local owner verification pending |

## Context and problem

The owner identified laboratory as the largest service by patient volume in the fictional center and chose collection waiting as its first operational decision. These are fictional assumptions, not measurements from a real facility. The existing application models four consultation specialties but no laboratory collection queue. No baseline wait or benefit has been observed; see `docs/discovery/laboratory-waiting.md` for discovery.

## Goals and non-goals

Provide a reproducible synthetic comparison of usual collection capacity and a two-hour additional position, with results for appointed and walk-in patients and the administrative capacity trade-off. Use the existing Python API and bilingual dashboard. Results are operational demonstrations, not patient-level recommendations or real-world effectiveness evidence. No clinical decisions, actual patient data, processing and referral turnaround simulation, staffing optimization, administrative queue simulation, inventory or real-world integration are included.

## Requirements and acceptance criteria

- **R1 — Synthetic inputs and reproducibility.** Generate a versioned synthetic history and future arrivals with explicit configuration and seeds. The history comprises the 28 calendar days immediately before the 30-calendar-day comparison; neither candidate uses the future realized arrivals to choose the busy period. Paired baseline and alternative runs use identical arrival and service-time realizations. `test_lab_reproducibility` checks identical outputs for identical seed/configuration, event order and paired inputs; changed seeds can change inputs. All generated events use the local operational timezone and no real data.
- **R2 — Queue and closure.** One shared, non-preemptive queue gives appointed patients priority starting at their appointment time if registered no later than 15 minutes afterward, inclusive. An early arrival is eligible before the appointment at walk-in priority. A late arrival after the grace period uses walk-in priority. Within each priority class, registration order is FIFO; simultaneous registrations use a stable synthetic sequence number. Re-evaluate priority whenever a position becomes free. Registrations in `[opening, closing)` are admitted; an arrival at or after closing is not admitted. The usual collection staff remain until all admitted patients are served, including any collection in progress, and their post-closing staff-hours are reported. `test_lab_queue_policy` covers early arrivals, the priority change while waiting, +15 minutes and immediately later, equal-priority FIFO, simultaneous ties, non-preemption and closure/overtime.
- **R3 — Wait and groups.** Wait is elapsed minutes from registration to collection start, including time before an early appointment and excluding collection duration. Report sample counts, median and 90th percentile separately for original appointment and walk-in groups. A late appointment remains in the appointment reporting group after losing queue priority. Empty groups have count zero and unavailable metrics; percentiles use the documented linear interpolation convention. `test_lab_wait_metrics` checks hand-calculated cases, group identity and empty groups.
- **R4 — Intervention and feasibility.** Select one fixed daily two-hour window from the preceding history by maximizing the number of registrations across all eligible consecutive whole-hour windows within opening hours; break ties by earliest start. Compare ordinary capacity with one extra position in that window. Reassign an existing administrative employee who is qualified for collection and available for the entire window; a missing qualification or availability makes the alternative infeasible and it must not be presented as an executable recommendation. The reassigned person works only during the two-hour window and does not take a new collection that cannot finish by the end of that window; an ongoing collection is never interrupted. Show lost available administrative staff-hours; do not infer administrative delay. `test_lab_scenario_feasibility` covers selection, tie-breaking, no leakage, unavailable/unqualified staff, end-of-window service and lost hours.
- **R5 — Stochastic comparison.** Run 30 paired replications by default with explicit independently derived seeds; report baseline, alternative and paired difference for each group's median and p90 wait, completed collections, usual-staff overtime and position utilization. For each measure show the mean across valid replications and the empirical 5th–95th percentile range of replication results, explicitly labeled as simulation variability, not a confidence interval or guarantee. Report contributing replication counts and missing groups; no change is claimed if unavailable. Utilization is busy minutes divided by staffed position-minutes, including overtime and the additional position's available window. `test_lab_paired_comparison` verifies the aggregation, reproducibility and unavailable cases. Bounds and resource limits must be documented and validated.
- **R6 — API and interface.** Provide the calculations through a versioned API and a bilingual local dashboard; display synthetic provenance, input configuration and seeds, baseline and alternative results, window, feasibility, lost administrative hours, group sample counts, variability and limitations. Provide loading, validation and error states; prevent stale results being presented as current. `test_lab_api_contract` and `lab_dashboard_parity` check API/UI consistency, infeasible and empty-group behavior and both languages.

## Design and decisions

1. **Discrete-event model:** A small Python discrete-event simulation is recommended because priority changes, shared positions and overtime depend on event order. Descriptive analytics cannot test a not-yet-observed extra position; a closed-form queue model does not naturally capture these policies. Compare a simple explicit event queue with SimPy and select the simplest testable implementation in an ADR. Validate deterministic cases by hand before stochastic comparisons.
2. **Fictional defaults for owner review:** Monday–Friday, 08:00–16:00 local time; two usual collection positions and two administrative employees, one qualified and fully available for reassignment. Use a versioned generation configuration with synthetic appointments and walk-ins, a morning demand peak and variable collection duration. Document exact distributions, no-show/cancellation and arrival rules in the implementation; no patient abandonment is modeled. These are illustrative assumptions, not measured facility characteristics. When no qualifying employee is available, report the alternative infeasible.
3. **Scope of capacity:** The added position and required equipment are assumed physically available in the fictional scenario; this must be displayed. Feasibility checks are limited to the modeled staffing and position assumptions, not a guarantee of legal or operational feasibility. A separate real deployment requires authorization and validation.
4. **Integration:** Keep the modular monolith and authoritative calculations in Python. Use a bounded scenario request through FastAPI, and show results in the existing TypeScript interface. Keep generated scenarios isolated from the appointment datasets. No database schema change is assumed; if persistence is required, amend this spec before implementing it.

## Risks and reversal

Appointment priority can cause long walk-in waits, including starvation under sustained demand; report both groups and make no maximum-wait guarantee. Historical synthetic peaks and behavior are assumptions. The scenario does not simulate administrative delays or laboratory processing. Bound runs and input sizes to prevent excessive resource use; document calculation time without inventing benchmarks. Remove or disable the isolated laboratory feature without deleting existing datasets.

## Tasks

- [x] **T1:** Specify and document deterministic event rules, configuration, distributions and synthetic data contract; compare event-engine alternatives in an ADR → R1–R4.
- [x] **T2:** Implement and verify synthetic inputs, priority, closure, overtime and wait calculations → R1–R3.
- [x] **T3:** Implement peak-window selection, feasibility, paired replications, capacity and uncertainty summaries → R1, R4, R5.
- [x] **T4:** Add validated API and bilingual dashboard with provenance, error and infeasible states → R6.
- [x] **T5:** Run unit, deterministic, API and browser checks; document assumptions, limitations, reproducibility and observed evidence → R1–R6.

## Traceability

| Requirement | Tasks | Planned test/evidence | Commit |
| --- | --- | --- | --- |
| R1 | T1, T2, T3, T5 | `test_lab_reproducibility` | — |
| R2 | T1, T2, T5 | `test_lab_queue_policy` | — |
| R3 | T1, T2, T5 | `test_lab_wait_metrics` | — |
| R4 | T1, T3, T5 | `test_lab_scenario_feasibility` | — |
| R5 | T3, T5 | `test_lab_paired_comparison` | — |
| R6 | T4, T5 | `test_lab_api_contract`, `lab_dashboard_parity` | — |

## Verification evidence

2026-12-28, uncommitted working tree based on `27fb8c2`:

- `.venv/bin/pytest -q` → `50 passed, 1 warning in 130.92s`; the warning is a Starlette TestClient deprecation. After adding additional feasibility and empty-group assertions, `.venv/bin/pytest -q tests/test_laboratory.py` → `6 passed, 1 warning in 1.49s`.
- `.venv/bin/ruff check clinicops app.py tests migrations` → `All checks passed!`; `ruff format --check` → `26 files already formatted`; mypy → `Success: no issues found in 11 source files`.
- Frontend lint, format check, typecheck, unit tests (`8 passed`), build and browser suite (`13 passed (1.2m)`) passed. `lab_dashboard_parity` exercised API parity, accessibility scan, language switching and infeasibility. Local API and dashboard were started and a synthetic comparison rendered.
- SDD validator reported only non-blocking warnings for the English `Status` field used by each specification.
- These results verify the synthetic implementation in tested cases; they do not establish real-world effectiveness or staffing feasibility.

## Amendments and open questions

- **2026-12-28 — Owner decisions:** Appointment and walk-in arrivals share one queue; priority, inclusive 15-minute grace, registration-to-start wait, separate median and p90, two-hour historical peak window, administrative reassignment, full-window qualification/availability and usual-staff overtime were selected during discovery.
- **2026-12-28 — Recommended defaults for review:** Following the owner's instruction to proceed with recommended choices, late appointments retain their original reporting group, the synthetic center operates Monday–Friday 08:00–16:00, and the additional experimental conventions above are proposed. These are assumptions for this specification, not observations. Exact demand and service distributions remain an implementation documentation task and must be configurable; material changes require an amendment.
- **Q1 — Owner:** Review this scope, the fictional defaults, event rules, feasibility limitations and acceptance criteria during implementation as necessary.

### Approved amendment — decision summary cards (2026-12-28)

The owner requested a concise, contemporary summary above the existing laboratory metrics and approved implementation. On 2026-12-28, `frontend/src/Laboratory.tsx` rendered ten metric rows after a successful comparison, but no decision-summary cards. This amendment changes the presentation of R6 and does not change the simulation, API contract or existing detailed table.

- **A1 — Concise decision context:** After a comparison finishes, show a compact summary above the detailed results. Include the selected two-hour window and whether the alternative is feasible under modeled assumptions. If infeasible, clearly say that the staffing condition is not met and do not propose opening the position. If results are missing, pending, rejected or inputs change, do not show stale or fabricated cards.
- **A2 — Waiting outcomes:** Show the API-provided paired mean change in median waiting minutes separately for patients with appointments and walk-ins. For each group, explicitly indicate whether the mean is lower, higher or unchanged, and use unavailable text for null values. Include units and make clear that results are synthetic simulation outcomes. The change is alternative minus baseline; do not infer a percentage or real-world outcome.
- **A3 — Operational trade-off:** Show the API-provided mean administrative staff-hours lost in the alternative for the complete simulated period, with units and period context. Do not present these hours as additional staffing cost or infer administrative delays. If the alternative is infeasible or the value is unavailable, show an unavailable state without a numerical estimate.
- **A4 — Transparency and usability:** Preserve the existing p90, uncertainty ranges, sample counts, detailed comparison and provenance below the cards, with a visible concise note directing the reader to them. The cards must support Spanish and English, keyboard and screen-reader use, narrow screens, and the existing light/green styling. Any suggested action must be conditional on the model's feasibility assumptions and must not claim a clinical, causal or real-world outcome.

**Acceptance:** `lab_decision_summary` checks card values against mocked and live API results for feasible, infeasible, positive/negative/zero and null changes, alternative hours, pending/error/stale states, language switching and mobile layout; automated accessibility checks cover the summary. Existing laboratory and dashboard regression tests continue to pass. Exact calculation values come from the existing API; frontend work is limited to localized formatting and direction labels.

**Tasks completed:** (1) Added response-based, localized summary cards and responsive styles → A1–A4; (2) added browser checks and ran the applicable frontend suite → A1–A4; (3) updated this evidence and the README → A1–A4. This amendment adds no new persistence, endpoint, data source, predictive model or agent.

**Evidence:** On 2026-12-28, `npm run lint`, `npm run format:check`, `npm run typecheck`, `npm test` (8 passed) and `npm run build` passed. `npm run test:e2e` → `14 passed (1.1m)`, including `lab_decision_summary` for directional, zero and unavailable values, mobile width, accessibility, language and error/loading states, and `lab_dashboard_parity` against the live synthetic API including infeasibility. The local UI was visually inspected. The backend was unchanged by this amendment; the previous 50-test backend run is recorded above. Owner review remains pending.

**2026-12-28 — Visual refinement:** Following owner feedback that the laboratory view felt unfinished, refine spacing, visual hierarchy, grouping, responsive layout and table readability within the approved A1–A4 presentation scope. Keep the same data, simulation semantics, accessibility, language support and workflows. Verify the existing browser parity/accessibility tests and inspect desktop and mobile layouts.

**Visual refinement verification:** On 2026-12-28, frontend lint, typecheck, unit tests (`8 passed`), build and formatting check passed; `npm run test:e2e` → `14 passed (1.1m)`, including laboratory parity and accessibility scans. Desktop at 1440px and mobile at 375px were visually inspected, with no horizontal page overflow observed. No backend calculations were changed. Owner review remains pending.

**Pre-closure verification (2026-12-28):** `.venv/bin/pytest -q` → `50 passed, 1 warning in 166.63s`; Ruff lint/format and mypy passed. Frontend lint, formatting, typecheck, unit tests (8 passed), build and browser suite (`14 passed (1.7m)`) passed. The SDD validator reported only the known non-blocking English-header warnings. The owner reviewed the local result.
