# Synthetic weekly specialty booking forecast

This feature forecasts recorded booking volume, not appointment requests, unconstrained demand or unmet need. The synthetic generator does not record rejected or unmade requests. Its forecasts are retrospective examples for the existing four consultation specialties; no staffing action or real-world effectiveness is implied.

## Target and point-in-time features

At Monday 00:00 in `America/Argentina/Buenos_Aires`, forecast the following Monday–Sunday target week, at least seven calendar days before its start. The outcome for each target day is the number of bookings active at noon on the preceding calendar day, matching the existing snapshot definition; sum the seven daily counts per specialty. A week is complete only when its entire Monday–Sunday interval lies within the configured data range. A fully observed weekly label is available after the Saturday-noon cutoff before its Sunday. A booking created at the issue/cutoff is included; a cancellation or reschedule recorded at the cutoff is excluded. Later changes are not known at that instant. A rescheduled booking is treated as its original event plus a separate replacement with its own creation timestamp.

The only alternative-model features are active target-week bookings at issue and the synthetic specialty. No future attendance, cancellation, session absence or capacity flags are used. A target label is used as history only when all its daily cutoffs precede the issue time. Weeks outside the configured data range are missing, not zero. Static assignment of a specialty to each synthetic booking is treated as known with the booking; no forecast is made for unobserved specialties.

## Baselines, selection and temporal evaluation

The baseline is the median of the four latest complete specialty-weeks whose labels were available at issue. At least four are required. The alternative is a scikit-learn `PoissonRegressor(alpha=1.0, max_iter=1000)` with one active-booking count and one-hot specialty; require at least eight eligible training examples per specialty. If the selected alternative is not available for a specialty, use the baseline if eligible and explicitly flag the fallback. Predictions are nonnegative.

For the default 2024-01-01 through 2025-06-30 dataset, train on target weeks ending no later than 2024-12-08, calibrate target weeks 2024-12-16 through 2025-03-16, and evaluate held-out target weeks 2025-03-24 through 2025-06-29. Weeks starting 2024-12-09 and 2025-03-17 are not fitting/scoring examples. They may enter a later rolling baseline after their labels are observable. Training examples must also have four in-range prior observed weekly labels and training outcomes must be known before the first calibration issue. Model selection compares pooled calibration MAE on specialty-weeks with both candidate predictions; ties and missing comparable calibration select the baseline. Selection and calibration stay fixed for test; known prior test outcomes may enter only the rolling baseline at later issue times.

Nominal 80% intervals use the 10th/90th quantiles of calibration residuals for the selected prediction by specialty. Require at least eight calibration weeks per specialty. Clip the lower bound at zero; do not clip to unknown future capacity. Report nominal and observed test coverage, average width and sample sizes; coverage is not guaranteed. Report candidate and selected MAE and signed error by specialty. The independent synthetic generation, lack of seasonality and small calibration sample limit interpretation; do not claim real-world performance.

## Reproducible synthetic evaluation

On 2026-12-29, the default generator configuration with seed 42 and model version 1.0.0 selected the Poisson alternative: pooled calibration MAE was 2.84 bookings versus 5.68 for the baseline across 52 comparable specialty-weeks. Each specialty contributed 44 training weeks, 13 calibration weeks and 14 held-out test weeks. Signed error is forecast minus observed; interval width is in bookings.

| Specialty | Baseline test MAE | Alternative test MAE | Alternative signed error | Test interval coverage | Mean interval width |
| --- | ---: | ---: | ---: | ---: | ---: |
| General medicine | 5.71 | 3.80 | -0.82 | 71.4% | 9.37 |
| Cardiology | 7.00 | 3.71 | -0.12 | 35.7% | 8.23 |
| Dermatology | 5.25 | 2.61 | 0.01 | 57.1% | 4.40 |
| Pediatrics | 4.39 | 3.75 | -0.72 | 85.7% | 10.96 |

These 14-week coverage estimates are imprecise and several are below the nominal 80%. They do not establish performance on another seed, a real center, or future demand. The API returns the unrounded values, configuration and library versions for the chosen dataset.
