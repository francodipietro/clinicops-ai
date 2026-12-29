# Specification index

Statuses follow the SDD workflow: Draft → Approved → In implementation → Implemented, awaiting local verification → Done; specifications may also be superseded or discarded. Approval is explicit.

| Spec | Title | Status | Depends on | Branch | Commit |
| --- | --- | --- | --- | --- | --- |
| [spec001](spec001-appointment-attendance-capacity.md) | Appointment attendance and specialty capacity MVP | Done (2026-12-23) | None | `spec/001-appointment-attendance-capacity` | 44e23f9; merge f702ad9 |
| [spec002](spec002-api-boundary.md) | PostgreSQL and API boundary for the existing operations dashboard | Done (2026-12-23) | spec001 (done) | `spec/002-api-boundary` | 3244be9; merge 71042f1 |
| [spec003](spec003-typescript-dashboard.md) | TypeScript dashboard with Apache ECharts | Done (2026-12-28) | spec002 (done) | `spec/003-typescript-dashboard` | 70280df; merge a8493d2 |
| [spec004](spec004-laboratory-collection-waiting.md) | Laboratory sample-collection waiting | Done (2026-12-28) | spec003 | `spec/004-laboratory-collection-waiting` | 4ab34d6; merge 0ecc60d |
| [spec005](spec005-laboratory-turnaround.md) | Laboratory processing and result availability | Done (2026-12-29) | spec004 | `spec/005-laboratory-turnaround` | 8dd4367; merge a103257 |
| [spec006](spec006-specialty-booking-forecast.md) | Specialty appointment-volume forecasting | Implemented and locally verified; awaiting closure | spec003 | `spec/006-specialty-booking-forecast` | — |
