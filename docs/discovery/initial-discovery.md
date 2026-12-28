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

## Owner's proposed service coverage — 2026-12-23

The owner identified laboratory services, general/geriatric medicine, pediatrics, dermatology, endocrinology, radiology, orthopedics/traumatology and cardiology as relevant services, with laboratory expected to have the highest patient volume. The list is illustrative, not exhaustive. This is a planning assumption for a fictional center, not a measured finding about a real organization. The existing MVP models only general medicine, cardiology, dermatology and pediatrics. Laboratory and radiology may involve collection, processing, imaging equipment and other workflows that need separate discovery; the current consultation-room capacity definition should not be applied automatically. Whether to expand the current MVP or specify a later increment remains to be decided. The relationship between general medicine and geriatrics, appointment rules and synthetic demand shares also remain open.

**Laboratory arrival decision — 2026-12-23:** For the fictional center, patients may arrive either with an appointment or without one for sample collection. The proportions, arrival patterns, priority rules and capacity allocation remain unspecified. This decision describes the proposed operating model, not observed data from a real facility. Laboratory processing arrangements remain to be determined.

**Laboratory processing decision — 2026-12-23:** In the fictional center, some samples are processed on site and others are referred externally, depending on the test type. Referral shares, processing times, transport schedules, test catalog and resource constraints remain unspecified synthetic assumptions. This decision does not imply an integration with an actual external laboratory.

**Initial laboratory decision — 2026-12-23:** The owner selected reducing waiting time for sample collection as the first laboratory outcome. Discovery should compare arrivals with appointments and walk-ins, collection capacity and waiting times. This is a planning objective for a fictional center, not evidence that an actual facility has excessive waiting. Model scope, queue policy, arrival patterns, staffing, measurement definitions and success thresholds require specification; processing and referral may provide context but do not automatically belong in this first increment.

**Laboratory queue decision — 2026-12-23:** The owner selected one shared sample-collection queue with priority for patients with appointments; walk-ins remain eligible for service. The point at which appointment priority applies, treatment of early or late arrivals, interruption of a collection already in progress, and safeguards against excessive walk-in waits still require definition and evaluation. No reduction in waiting time is assumed without evidence.

**Late-arrival policy — 2026-12-23:** A patient arriving with an appointment retains appointment priority when arrival is no more than 15 minutes after the scheduled time, inclusive. After that, the patient joins the walk-in priority class. Collection already in progress is never interrupted. When priority begins for early arrivals and how to prevent excessive walk-in waits remain open.

**Early-arrival policy — 2026-12-23:** Appointment priority begins at the scheduled appointment time. Before then, an early arrival may be served if no higher-priority patient is waiting. The appointment retains priority after its scheduled time only if the patient arrived within the agreed 15-minute grace period. FIFO tie-breaking and the safeguard against excessive waits for walk-ins remain to be specified; no service already underway is interrupted.

**Walk-in waiting policy — 2026-12-23:** The owner chose to preserve appointment priority rather than automatically promote walk-ins based on waiting time. Monitor and show walk-in waiting times separately so increases are visible. This policy does not guarantee a maximum wait or prevent starvation under sustained priority demand. Alert thresholds and the comparison baseline are not yet defined; their selection requires evidence or explicit owner approval.

**Laboratory waiting measures — 2026-12-23:** The owner selected the median and 90th percentile of sample-collection waiting time, reported separately for patients with appointments and walk-ins. These are synthetic, descriptive or simulated measures as applicable; the event boundaries, reporting windows, sample-size treatment and comparison baseline remain to be defined. The 90th percentile summarizes the upper end of waits; it is not a maximum or service guarantee.

**Laboratory waiting-time boundary — 2026-12-23:** The owner defined waiting time as elapsed time from registration until the start of sample collection. This includes any time spent waiting after early registration and excludes collection duration. Measure the median and 90th percentile separately for patients originally arriving with appointments and walk-ins; Proposed reporting assumption: a late appointment that loses queue priority remains in the original appointment group for reporting. The clock and event-recording assumptions must be specified before implementation.
