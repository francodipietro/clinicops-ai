# Synthetic dataset, dictionary and assumptions

This generator is an independent fictional example, not a representation of a real center. Default configuration spans January 2024 through June 2025 inclusive; metadata records the generator version, all generation parameters and random seed. The same configuration, generator and Python environment reproduce logical records. Use `python -m clinicops --seed 42` to create the artifacts described in the README. The provider validates the synthetic origin and basic integrity before analytics; a future external provider requires separate authorization and validation.

## Data dictionary

| Entity | Fields | Meaning |
| --- | --- | --- |
| Metadata | origin, generator_version, config | Synthetic source, generation version, seed, date range and probabilities. |
| Session | id, specialty, professional_id, room_id, start, end, unavailable | Assigned professional and room, with local timezone-aware timestamps. Unavailable sessions contribute no capacity. |
| Appointment | id, session_id, start, end, created_at, outcome, outcome_at | A booking and its eventual event. Outcomes are attended, no_show, canceled or rescheduled. |
| Rescheduled appointment | rescheduled_from | References the original rescheduled appointment; creation coincides with the original status change. |

Four specialties each have one room and two five-hour weekday sessions, each with a separate professional, between 08:00 and 18:00 in America/Argentina/Buenos_Aires. Each session contains ten 30-minute slots. Session absence is an independent Bernoulli draw (default 0.03); each available slot is booked independently (0.72); the booking is created uniformly 2–35 days before its appointment. Independent outcome probabilities are 0.08 cancellation, 0.12 no-show and otherwise attendance. Cancellations occur uniformly 1–36 hours before the scheduled time. A configurable fraction of initially attended appointments (0.03) is rescheduled one hour before the original start, but only where the following 30-minute slot is empty and within the same session. The replacement attends. Conflicting assignments and bookings are rejected. Availability is assumed known at the cutoff; absence is not generated as a later event.

The independent distributions, fixed durations, reschedule constraint and lack of seasonality, heterogeneous behavior or real calibration limit realism. Generation does not use observed facility or patient data. Latent random draws are not model features. Do not infer real-world accuracy or business benefit from the resulting evaluation.

## KPI definitions

For each specialty and appointment date, the cohort contains bookings created by 12:00 local time on the preceding calendar day that were not canceled or rescheduled by that instant. Later cancellations and reschedules remain in the cohort and are reported separately. Count each mutually exclusive eventual status; the status rate is the status count divided by the resolved cohort size. Zero denominator is unavailable. The validator and analytics also support unresolved outcomes, which are excluded from resolved-rate denominators; generated outcomes are all resolved.

Available capacity is the sum of minutes in assigned sessions that are not unavailable; booked minutes are the sum of active cohort appointment durations. Utilization is booked minutes / available minutes, unavailable at zero capacity. Rooms and professionals cannot be assigned to overlapping sessions. This is booked utilization, not actual attendance and not unmet demand. A cancellation before the snapshot is excluded; a later cancellation remains booked at the snapshot.
