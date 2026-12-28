# Laboratory sample-collection waiting: discovery brief

## Problem and evidence

The owner identified laboratory services as the largest source of patient volume in the fictional center and chose reducing waiting for sample collection as the first laboratory outcome. These are project assumptions and objectives, not observations from an actual facility. No baseline wait, demand share or improvement is yet measured. Initial data will be synthetic.

## Confirmed operating assumptions

- Patients arrive with appointments or as walk-ins. Some analyses are processed in-house and others are referred externally by test type; details are not yet defined.
- One shared collection queue gives appointment patients priority from the scheduled time if they arrive no more than 15 minutes late, inclusive. Before the scheduled time an early arrival can be served if no higher-priority patient is waiting. After the grace period a late arrival has walk-in queue priority.
- A collection in progress is never interrupted. Appointment priority is preserved; walk-in wait is monitored rather than automatically changing queue priority. This rule provides no maximum-wait guarantee and can cause starvation under sustained appointment demand.
- Waiting time is elapsed time from registration to collection start, including time before an early patient's appointment, excluding collection duration. Report median and 90th percentile separately by original arrival category. For reporting, the recommended assumption is to retain late arrivals in the original appointment group even if they lose queue priority; this remains to be confirmed.

## Recommended first capability — proposal, not an approved specification

Create a reproducible synthetic collection process and compare a documented baseline with one operational scenario, such as adding collection capacity in a selected time window. Show the distributions of waits, the two selected metrics by arrival group, completed collections, resource use and uncertainty across repeated runs. A discrete-event simulation is a candidate because arrivals and shared collection capacity contend over time; compare it with simpler descriptive or analytical alternatives before selecting it. Results must be labeled synthetic and must not imply that a specific staffing change is feasible or effective in a real organization.

Processing and external referrals are known parts of the proposed center, but their detailed turnaround and equipment models should enter the first increment only if needed for the selected collection decision. Medical specialties can be expanded separately under an approved spec; adding labels alone must not pretend to model laboratory or radiology workflows.

## Outstanding assumptions to resolve in specification

1. Registration and collection events, service hours, staffing, number of collection positions, appointment slots, walk-in volumes and arrival patterns.
2. FIFO tie-breaking and treatment of multiple appointments, early arrivals, no-shows, patients who leave and the end of the working day.
3. Synthetic laboratory demand relative to other services and the mix of appointed and walk-in patients; these are configurable assumptions, not measured facts.
4. Exact comparison scenario, feasible staffing constraints, run seeds and replication count, uncertainty method, reporting period and minimum sample-size behavior.
5. Definition of a meaningful improvement and acceptable trade-offs, including how to display long walk-in waits. No threshold or operational effect is asserted in advance.
6. How results integrate with the existing local dashboard and data provider without changing the approved MVP silently.

## Proposed validation

Check timestamp ordering and group assignment; verify the 15-minute boundary, early-arrival rule and non-interruption; test FIFO once specified; verify zero arrivals and capacity edge cases; compare a deterministic scenario against hand-calculated waits; and reproduce scenario comparisons with explicit seeds. An approved spec must define executable acceptance criteria, traceability, baseline and comparison scenario before implementation.

## SDD status

This document records discovery and its original open questions. [spec001](../../specs/spec001-appointment-attendance-capacity.md) covers appointment operations; [spec004](../../specs/spec004-laboratory-collection-waiting.md) records the approved laboratory scope, decisions and implementation evidence. Where the discovery notes above describe alternatives or questions, the specification is authoritative for the implemented behavior.
