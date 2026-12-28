# Specification index

Statuses follow the SDD workflow: Draft → Approved → In implementation → Implemented, awaiting local verification → Done; specifications may also be superseded or discarded. Approval is explicit.

| Spec | Title | Status | Depends on | Branch | Commit |
| --- | --- | --- | --- | --- | --- |
| [spec001](spec001-appointment-attendance-capacity.md) | Appointment attendance and specialty capacity MVP | Done (2026-12-23) | None | `spec/001-appointment-attendance-capacity` | 44e23f9; merge f702ad9 |
| [spec002](spec002-api-boundary.md) | PostgreSQL and API boundary for the existing operations dashboard | Done (2026-12-23) | spec001 (done) | `spec/002-api-boundary` | 3244be9; merge 71042f1 |
| [spec003](spec003-typescript-dashboard.md) | TypeScript dashboard with Apache ECharts | Implemented, awaiting local verification | spec002 (done locally) | `spec/003-typescript-dashboard` | — |
