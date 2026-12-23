# MVP implementation plan

The owner approved spec001 and its proposed architecture on 2026-12-22. The implementation follows its requirements and preserves the noon snapshot as an immutable point-in-time view. No performance or business outcome is assumed.

1. Define the synthetic configuration, generation distributions, event and availability model, validation rules, point-in-time views, metric definitions and feature availability; record all assumptions. Set up a repeatable Python environment, local data files and quality commands.
2. Generate schedules, room assignments, availability, appointments and dated status events from explicit configuration and seed; validate relations, chronology and conflicts, and record provenance. Verify repeatability and invalid cases (R1–R3, R11).
3. Compute resolved outcome and capacity metrics against independent fixtures, including zero denominators, absences and conflicting capacity (R4–R5).
4. Assemble specialty-day examples using only cutoff-available fields; fit the baseline and alternative, select on calibration, evaluate on untouched test, compute bounded empirical intervals and report insufficient samples (R6–R8).
5. Connect the dashboard to the same analytical services, labeling historical, synthetic and forecast values; show empty states and no patient identifiers (R3–R6, R9, R11).
6. Exercise the complete local demo, update product and reproducibility documentation, run appropriate quality checks and record actual results in the spec (R1–R11).

Each task includes tests citing its requirement. Model selection must not use final-test outcomes. The synthetic generator must preserve both cutoff-time events and eventual outcomes. The localhost demo is not authenticated or appropriate for real data. Commands and dependency versions are recorded only after they are established and verified.
