# Initial problem discovery

## Brief and evidence

ClinicOps AI is an independent synthetic-data portfolio initiative for outpatient operations, not a deployment at or endorsement by a real facility. The owner supplied a broad project brief and selected appointment attendance and specialty capacity on 2026-12-22. No facility-specific process, operational records, stakeholder interviews, measured baseline or intervention effect has been supplied. The repository inspection on the same date found only the initial README and license and no application. The opportunities below are hypotheses, not validated facility problems.

## Personas and hypotheses to validate

| Persona | Decision hypothesis | Validation prompt |
| --- | --- | --- |
| Director | Decide where capacity and operational attention are warranted | Which economic or service outcome and planning horizon matter? |
| Operations manager | Compare available and booked specialty capacity | How are sessions, absences, rooms and unavailable slots recorded? |
| Administrative coordinator | Plan reminder workload using expected aggregate no-shows | When is outreach scheduled, which bookings are eligible, and what actions can staff take? |
| Laboratory manager | Monitor test processing and resources in a later increment | Which bottleneck and turnaround measure are decision-relevant? |

These personas and workflows are proposed for owner validation; no interview with actual staff is claimed.

## MVP candidates

| Candidate | Hypothesized business value | Relative complexity and dependencies | Trade-off |
| --- | --- | --- | --- |
| Appointment attendance and capacity | Plan reminders and identify specialty capacity patterns; links administrative and operations decisions | Moderate: appointment histories, schedules, temporal forecasting and transparent rates | No proof that reminders change attendance; booked slots do not establish unmet demand. |
| Reception waiting and workload | Expose queues and staffing pressure | Higher: arrival, service and queue-event assumptions; realistic waiting target | More assumptions needed before trustworthy waiting predictions; simulation becomes tempting early. |
| Laboratory demand and turnaround | Support workload and processing planning | Higher: order, collection, equipment and processing pathways | Strong domain depth but broader synthetic data model and validation burden. |

The owner selected the first candidate and aggregate outreach planning. Show one-day-ahead expected no-show counts by specialty and date using bookings known at 12:00 local time on the preceding calendar day, plus booked counts and uncertainty; the user decides staffing. The snapshot includes bookings active at the cutoff; previously canceled or rescheduled bookings are excluded. Later cancellations and reschedules remain in the snapshot population and are evaluated and reported separately, not counted as no-shows. The forecast is not an estimate of outreach effectiveness and must not rank individual patients.

## Elicitation sequence

1. Confirm booking eligibility and cancellation/reschedule handling.
2. Define the utilization comparison window. The owner selected professional consultation minutes after recorded absences, subject to room availability, as the capacity denominator. Rooms are assigned to sessions in advance; count only available, non-overlapping room and professional minutes and flag conflicts.
3. Agree on synthetic facility size, specialties and operational calendar as explicitly fictional assumptions; validate personas and workflows without implying real-site evidence.
4. Choose evaluation windows, baseline, uncertainty method and minimum data requirements; agree what the demo must show rather than inventing a performance target.
5. Confirm local deployment, users/access, interface language and reproducibility expectations before architecture decisions.
6. Review scope, unresolved trade-offs, measurable acceptance tests and incremental roadmap, then explicitly approve the specification before implementation.

## Incremental roadmap: proposals, not commitments

- **MVP:** synthetic appointment histories and schedules, capacity and attendance analytics, aggregate no-show forecasts with baseline and uncertainty, and a decision-oriented interface.
- **Patient flow:** measure and compare waiting and reception scenarios, contingent on defensible process assumptions; use discrete-event simulation only where it adds decision value.
- **Laboratory operations:** demand, turnaround and bottleneck analytics, followed by resource and inventory scenarios if justified.
- **Resource decisions:** optimize a bounded scheduling or allocation decision against an explicit baseline and feasibility constraints.
- **Conversational access:** controlled, grounded access to established metrics and scenarios after deterministic services exist; compare simple tool use with alternatives and allow operation without a paid LLM.

Each later increment needs its own owner-validated scope, independently executable acceptance criteria and approved spec. These ideas have not been validated or scheduled.

## Recommended defaults selected under owner instruction

The owner requested proceeding with recommended options. The draft therefore uses the fictional facility, mutually exclusive outcomes, evaluation design and local demo assumptions in D8–D10 of [spec001](../../specs/spec001-appointment-attendance-capacity.md). These are design assumptions, not observations from a healthcare facility or validation by its staff. Architecture and model alternatives are documented in the proposed [architecture ADR](../adr/0001-mvp-architecture.md) and [forecast ADR](../adr/0002-forecast-evaluation.md).
