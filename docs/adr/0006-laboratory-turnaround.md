# ADR 0006: Paired laboratory turnaround scenarios

Status: accepted for spec005 implementation.

Use a bounded, in-memory Python event model fed by an explicit adapter over the spec004 usual-capacity synthetic collection process. Model the on-site two-position FIFO queue and weekday referral departures, and expose aggregate paired results through FastAPI. A descriptive synthetic event table alone cannot evaluate counterfactual pickup scheduling; a new orchestrator, external partner integration or persisted dataset would add complexity without a requirement. Stable per-analysis random streams preserve identical exogenous inputs across scenarios, and deterministic event and calendar tests support verification. This design does not validate the synthetic model against a real facility; a separately authorized real deployment requires independent data, security and operational validation.
