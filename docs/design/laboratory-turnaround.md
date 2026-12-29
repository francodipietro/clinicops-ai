# Synthetic laboratory result-availability methodology

This demonstration tracks fictional samples from completed sample collection to result availability at the center. Availability does not mean delivery to or receipt by a patient or clinician. Elapsed times include nights and weekends; no clinical result, verification, communication, actual courier or real-world performance is represented.

## Cohort and reproducibility

The model reuses the usual-capacity spec004 collection generator and event simulation without changing its API or behavior. The cohort includes eligible completions from the 28-day synthetic collection history as well as collections generated in the requested period, so a collection crossing the period boundary is not dropped. The model does not simulate processing queues before the period and assumes no earlier backlog; this is a warm-up limitation. Each collection completed within the configured half-open calendar period has exactly one synthetic analysis. An internal key combines the collection day and sequence; keys are never returned by the API. A master seed produces independently seeded replications with the same spec004 stream allocation. Route and duration draws derive from the master seed, replication index and stable collection key, independently of event processing order. Each baseline/alternative pair therefore uses the same samples, routes and durations. Default configuration uses 30 calendar days and 30 replications; both are bounded at 30.

A fictional analysis independently follows the on-site route with probability 0.70 or the referral route with probability 0.30. These are operational demonstration categories, not actual test categories or observed proportions. On-site processing duration is triangular with minimum 10, mode 20 and maximum 35 minutes. External processing duration is triangular with minimum 16, mode 20 and maximum 24 elapsed hours; return of the simulated result takes a further fixed two elapsed hours.

## Events and constraints

On site, two identical positions serve one FIFO queue ordered by collection completion and stable key. Positions start new jobs on weekdays from 08:00 inclusive to 18:00 exclusive; a job started before closing may finish afterward. Holidays, staff shortages, equipment failure and clinical validation are not modeled. Availability follows on-site processing completion.

Referred samples wait for a weekday 15:00 pickup. The alternative adds a weekday 11:00 pickup without removing the 15:00 pickup. A sample ready at the exact pickup time is eligible; weekends roll over to the next weekday. Capacity is unlimited in the model. Following pickup, the external service and result return are continuous elapsed time, without an external queue. The result becomes available at the center after the return. The alternative is infeasible if the configured additional courier is unavailable; no alternative or difference results are returned in that case.

The model counts the distinct modeled departures carrying at least one cohort sample before the follow-up cutoff, and the number of cohort samples dispatched. These counts are not fleet-wide departures and do not represent a contract or cost. The two-hour return is an illustrative communications delay, not transport of an actual report or delivery to a person.

## Metrics and limitations

Elapsed turnaround is split into on-site queue and processing, or referral pickup wait, external processing and return. The cohort is followed to 14 calendar days after its exclusive end; analyses not available by that cutoff are censored. Counts include censored analyses, while turnaround percentiles and stage averages use only complete cases. Empty groups have unavailable statistics. Replication-level medians and p90 values use linear interpolation; paired differences are alternative minus baseline. The reported mean and empirical 5th–95th percentile range describe variation between valid synthetic replications, not a confidence interval. Contributing replication counts are reported.

No connection to a real facility, test catalogue, sender, laboratory or courier exists. One analysis per collection, route mix, timing distributions, position count, availability and schedules are modeling assumptions. No holiday calendars, rejected samples, reruns, extra clinical checks, transport capacity, cost or real-world feasibility are modeled.
