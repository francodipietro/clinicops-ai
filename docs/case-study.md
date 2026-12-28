# ClinicOps AI: a synthetic outpatient operations case study

## Challenge

Outpatient managers may need to understand appointment attendance and available consultation capacity before assigning reminder workload. No claim is made that a particular real facility has this problem: the workflows and facility in this independent portfolio project are fictional and require stakeholder validation.

## Approach

The MVP generates reproducible synthetic schedules, room assignments, appointment bookings and eventual outcomes. Deterministic calculations form noon-snapshot cohorts, report attendance and booked utilization, and produce aggregate specialty-day features. A local dashboard presents historical outcomes alongside retrospective one-day-ahead forecasts and their uncertainty. Users decide staffing; the project does not estimate the effect of reminders or make clinical decisions.

A Python modular monolith separates generation and validation, analytical calculations, forecasting and presentation. PostgreSQL stores synthetic operational datasets, FastAPI supplies a React/TypeScript dashboard, and Apache ECharts renders the historical series; Streamlit remains a rollback option. DuckDB remains available for legacy reproducibility exports. Architecture and modeling alternatives are documented in the ADRs. A historical-rate baseline is compared against a regularized count model on chronological periods, and selection uses calibration rather than the final test set.

## Demonstrated findings

For seed 42 under the recorded environment, the calibration period selected the baseline. On the synthetic test period, specialty-day no-show-count MAE was approximately 0.89–1.10; nominal 80% interval coverage ranged approximately 69%–83% by specialty. See the [evaluation methodology](design/model-evaluation.md) for exact conditions and reproducibility. These results demonstrate the mechanics of an evaluation, not effectiveness at a real facility. No monetary savings or improved attendance were measured.

## Potential use and limitations

A validated real-world version could help coordinators plan workload and managers compare capacity, subject to usable data and local operational validation. The synthetic generator has independent distributions, fixed durations and simplified rebooking; its results do not establish generalization. Before any real deployment, obtain authorized data access; validate provenance, privacy, security and access controls; assess bias, model performance and interval calibration on representative data; and establish monitoring, operational workflows and governance. No regulatory compliance is claimed.
