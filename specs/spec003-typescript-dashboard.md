# spec003 — TypeScript dashboard with Apache ECharts

| Field | Value |
| --- | --- |
| **Status** | Done (2026-12-28) — approved 2026-12-23 |
| **Date** | 2026-12-23 |
| **Branch** | `spec/003-typescript-dashboard` |
| **Depends on** | spec001 and spec002 — done locally; spec002 included in the authorized push |
| **Constitution** | Compliant; owner verified locally |

## Context and problem

The owner selected a TypeScript frontend, animated Apache ECharts and a staged migration after the PostgreSQL/FastAPI boundary. The owner selected React + TypeScript + Vite on 2026-12-23. The existing Streamlit interface (`app.py`) has four decision views, three tabular outputs, three headline metrics and one historical line chart; its operational data comes through the API. The owner previously requested the language control in a top-right three-dot settings menu; Streamlit's native menu could not host it, so its placement was deferred to the replacement frontend.

Read-only measurement on 2026-12-23 against the local API and the existing seed-42 dataset: `/metrics` returned 1,564 specialty-day rows and totals of 21,207 snapshot bookings, a no-show fraction of 0.12778799453010797 and booked utilization of 0.6992087042532147; the forecast for 2025-04-01 and the evaluation each returned four specialty rows, and the selected model was the baseline. These values are synthetic reference data, not real-world performance. Source: local spec002 API and `docs/design/spec002-api-contract.md`. spec002 is closed locally, with its commits not yet pushed; no additional push is authorized by this specification.

## Goals and non-goals

Deliver a professional, responsive React/TypeScript dashboard that consumes the existing versioned API, preserves the current operational decision flows and results, replaces the historical line chart with animated Apache ECharts, and supports Spanish and English. Provide a usable local development and build workflow without disrupting the PostgreSQL dataset.

Exclude new business metrics, calculation rules, clinical decisions, real data, authentication, external deployment, laboratory processes, new simulation or optimization scenarios, and additional chart types beyond the current historical series. The forecast remains a retrospective synthetic demonstration. Do not calculate domain metrics in the frontend. Existing Streamlit files may be retained as a documented rollback during the transition; removal or deletion of saved data is not required.

## Requirements and acceptance criteria

Acceptance test names identify the verification to be implemented. For API-driven numeric results use exact JSON values before presentation formatting; preserve current display rounding, null semantics, units and cutoff labels. The comparison baseline is the existing seed-42 dataset and the measured API responses; no real-world benefit is implied.

- **R1 — API boundary.** WHEN the interface requests operational data, THE SYSTEM MUST obtain it from the versioned API. **Acceptance:** `frontend_api_boundary` intercepts browser requests and verifies dataset creation/reuse, metadata, filtered metrics, forecast and evaluation requests use the documented endpoints; no operational dataset is embedded, generated in the browser or fetched directly from PostgreSQL.
- **R2 — Existing decision views.** WHEN the user opens the dashboard, THE SYSTEM MUST provide historical operations, planning forecasts, model evaluation and assumptions. **Acceptance:** `existing_views_and_provenance` verifies all four views, synthetic-data labeling, retrospective forecast and human-decision caveats, dataset provenance, and absence of patient identifiers.
- **R3 — Filters and parity.** WHEN the user changes the seed, specialties or historical date range, THE SYSTEM MUST display the matching API results and preserve the existing filter semantics. **Acceptance:** `seed42_filtered_parity` compares displayed counts, rates, capacity, tables and historical time series to mocked and live API responses for default seed 42, a specialty subset, date subset, empty selection and zero/null denominators; domain-value differences = 0 before display formatting.
- **R4 — Forecast and evaluation.** WHEN the user selects an eligible forecast date, THE SYSTEM MUST display API-provided booked counts, expected no-shows, intervals, cutoff and evaluation summaries. **Acceptance:** `forecast_and_evaluation_parity` checks all four specialties for 2025-04-01 against API fixtures, null/insufficient-history states and evaluation sample sizes, without patient rankings or invented values.
- **R5 — Language and settings.** WHEN the user opens the application without a configured language override, THE SYSTEM MUST default to Spanish and make Spanish and English selectable in a keyboard-accessible three-dot settings menu at the upper right. **Acceptance:** `language_settings_preserve_filters` switches Spanish → English → Spanish and verifies text, specialty labels, table headings, chart labels and preserved seed, specialty and date selection. Stable API identifiers must never be replaced by translated labels. The default may be configured at build time as `es` or `en`, with `es` used when unset; session changes do not modify the configured default.
- **R6 — Light appearance and responsive layout.** WHEN the application is opened without a user-selected theme, THE SYSTEM MUST show a light interface usable at desktop and narrow mobile widths. **Acceptance:** `light_and_responsive_layout` checks the light default and that controls and content are usable without horizontal page overflow at 320px and 1280px viewport widths.
- **R7 — Animated chart.** WHEN historical time-series data is displayed, THE SYSTEM MUST render the existing bookings and no-show series as an Apache ECharts visualization using values supplied by the API. **Acceptance:** `echarts_series_match_api` verifies x-axis dates, both series and values against API fixtures; `echarts_animation_enabled` checks an entry/update animation is configured under normal motion preferences. No new chart type or derived KPI is introduced.
- **R8 — Accessible alternative and reduced motion.** WHEN reduced motion is requested or a user cannot use the chart, THE SYSTEM MUST provide an accessible non-graphical equivalent and avoid animation under the reduced-motion preference. **Acceptance:** `chart_reduced_motion_and_table` verifies the animation is disabled with `prefers-reduced-motion: reduce`, that the same dated values are available in an accessible table, and that the settings and filters are operable with a keyboard.
- **R9 — Errors and loading.** WHEN an API request is pending, unavailable or rejected, THE SYSTEM MUST show a localized loading or error state without presenting stale data as current. **Acceptance:** `api_loading_and_errors` exercises delayed responses, disconnected API, validation errors and dataset quota 409 in both languages; it verifies recoverable retry and no fabricated results.
- **R10 — Reproducible local workflow.** WHEN a developer follows the documented local instructions, THE SYSTEM MUST run the API and PostgreSQL with the TypeScript dashboard and build the frontend from locked dependencies. **Acceptance:** `frontend_local_end_to_end` uses an isolated synthetic PostgreSQL database, starts the API and frontend, completes a seed-42 dashboard flow, runs the frontend build, and verifies no calls to external paid services. Documentation states supported versions, commands and rollback.

## Design and decisions

- **D1 — UI stack:** The owner selected React + TypeScript + Vite. Vanilla TypeScript has fewer dependencies but entails more manual state and UI composition; React adds build and dependency overhead in exchange for maintainable interactive components. The API and Python calculation modules remain authoritative.
- **D2 — Visualization:** The owner selected Apache ECharts. Replace the current historical chart with animated equivalent series; no claim of faster performance or improved outcomes is made. Respect reduced-motion preferences and retain a table alternative.
- **D3 — Integration:** Browser operational requests use the spec002 API exclusively. Use a local Vite development proxy for `/api` to the localhost FastAPI service so the backend need not accept broad CORS origins. Static copy and frontend assets are not operational data. Production deployment configuration is out of scope.
- **D4 — Localization:** Keep stable API identifiers separate from translated labels, addressing the prior language-switch regression. Use a custom top-right three-dot settings menu, not the Streamlit native menu. Default Spanish and light appearance; support a documented build-time language default of `es` or `en` for a later English demo without assuming a deployment.
- **D5 — Scope and parity:** Replace the presentation layer while preserving existing domain behavior and API results. The new interface, animations and menu are explicitly approved presentation changes; they do not alter the underlying business calculations. Keep Streamlit as a rollback option until the owner completes local verification.

## Risks and reversal

A visual redesign can change how results are interpreted: preserve labels, units, provenance and API-based parity tests. Animations can impair accessibility: respect reduced-motion preferences and expose the same data as a table. Network errors can be mistaken for empty data: implement separate localized states. Frontend and API schemas can drift: validate responses and check contract fixtures in CI. React and browser tests add maintenance and runtime cost; keep the tooling limited to this slice. Roll back by returning to the existing Streamlit dashboard and the spec002 API without deleting the PostgreSQL volume or synthetic data.

## Tasks

- [x] **T1** Capture seed-42 API fixtures and existing dashboard behavior; specify UI/API response contracts, test data and comparison tolerances → R1–R4, R7.
- [x] **T2** Build the React/TypeScript/Vite shell, typed and runtime-validated API client, local proxy and loading/error states → R1, R9, R10.
- [x] **T3** Implement all current dashboard views and filters with API-provided values and provenance → R2–R4, R9.
- [x] **T4** Implement the top-right settings menu, bilingual copy, stable specialty IDs, configurable default language, light default and responsive layout → R5, R6.
- [x] **T5** Implement the historical ECharts series, animation and reduced-motion/accessible-table behavior → R7, R8.
- [x] **T6** Add unit, browser and API integration tests, accessibility checks and locked dependencies; run backend and frontend checks, document local usage, architecture and rollback, and record real evidence → R1–R10.

## Traceability

| Requirement | Tasks | Test/evidence | Commit |
| --- | --- | --- | --- |
| R1 | T1, T2, T6 | `frontend_api_boundary and seed42_filtered_parity` (browser, live isolated API) | 70280df |
| R2 | T1, T3, T6 | `existing_views_and_provenance and forecast_and_evaluation_parity` | 70280df |
| R3 | T1, T3, T6 | `frontend_api_boundary and seed42_filtered_parity`, `dataset_seed_change_and_reuse`, `unavailable_metrics_and_forecasts` | 70280df |
| R4 | T1, T3, T6 | `existing_views_and_provenance and forecast_and_evaluation_parity`, `unavailable_metrics_and_forecasts` | 70280df |
| R5 | T4, T6 | `language_settings_preserve_filters and light_and_responsive_layout`, `configured_english_build_default`; `tests/preferences.test.ts` | 70280df |
| R6 | T4, T6 | `language_settings_preserve_filters and light_and_responsive_layout`; manual screenshot | 70280df |
| R7 | T1, T5, T6 | `tests/chart.test.ts`, `chart_reduced_motion_and_table` | 70280df |
| R8 | T5, T6 | `chart_reduced_motion_and_table`, `accessible_dashboard_views`; `tests/chart.test.ts` | 70280df |
| R9 | T2, T3, T6 | `api_loading_and_errors`, `validation_and_connection_errors_are_localized` | 70280df |
| R10 | T2, T6 | `frontend_local_end_to_end` | 70280df |

## Verification evidence

2026-12-23, uncommitted working tree on base `e314281`:

- Backend: `.venv/bin/pytest -q` → `44 passed in 159.42s`; Ruff lint/format and mypy checks passed.
- Frontend: `npm run lint`, `npm run format:check`, `npm run typecheck`, and `npm run build` passed; `npm test` → `Test Files 3 passed (3)`, `Tests 8 passed (8)`.
- Isolated browser integration: `npm run test:e2e` → `11 passed (56.1s)`. The suite starts its own PostgreSQL, API and frontend; checks include API parity, all four views, seed reuse, both languages, English build default, responsive layout, error states, reduced motion and automated accessibility scans. The evaluation sample-size assertions were subsequently added; `npx playwright test -g existing_views_and_provenance` → `1 passed (11.5s)`.
- Visual review: Spanish desktop screenshot in `docs/media/dashboard-es.png`; 320px mobile checked for horizontal page overflow. Owner approved local review on 2026-12-28.
- SDD validator: `python3 /home/fdipietro/.agents/skills/sdd-status/scripts/spec_check.py .` completed with three non-blocking warnings: its Spanish header check expects `Estado`, while all three project specifications use the English `Status` field.
- Counts and rates are synthetic; these checks establish implementation behavior for exercised cases, not real-world effectiveness or regulatory compliance.

After the owner's local review on 2026-12-23: `npm run lint`, `npm run format:check`, `npm run typecheck` and `npm run build` passed; `npm test` reported 8 passed; `npm run test:e2e` reported `12 passed (52.8s)`, including the new rendered-frame, single/all specialty selection and redundant-request checks. In three local development-browser observations with an existing seed-42 dataset, the chart appeared after 1,610 ms, 1,601 ms and 1,530 ms respectively; the initial render issued one metrics request and no evaluation request. These measurements are illustrative of this environment, not a performance guarantee. First-time synthetic dataset generation and later filtered requests still require API processing.

## Amendments and open questions

- **2026-12-23 — Local review:** The owner reported that chart animation was not visibly apparent, individual specialty filtering was unclear, and loading felt slow; they approved the white-and-green appearance. Correct the chart animation while respecting reduced motion; explain that specialties may be combined and add direct single/all selection; eliminate redundant initial metric requests and load evaluation data when its views require it. This refines R3, R7 and R10 without changing business calculations or the API contract. Verify actual rendered animation frames, selection semantics and request counts alongside existing parity and accessibility checks.

- **Q1 — Resolved by owner:** Use React + TypeScript + Vite and Apache ECharts.
- **Q2 — Resolved by owner:** Migrate the existing historical bookings and no-show chart to animated ECharts and preserve the existing four views; additional charts are outside this specification.
- **Q3 — Resolved by prior owner request:** Place the language selector in a top-right three-dot settings menu; use Spanish and a light theme by default. A configurable English default supports the owner’s later English-language publication.
