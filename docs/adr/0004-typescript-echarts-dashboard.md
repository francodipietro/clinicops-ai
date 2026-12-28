# ADR 0004: React/TypeScript dashboard and Apache ECharts

**Status:** Accepted in spec003 on 2026-12-23; local implementation awaiting review.

## Decision

Use React, TypeScript and Vite for the frontend and Apache ECharts for the existing historical bookings and no-show series. A typed client also validates API responses at runtime. Every operational request is sent to the spec002 FastAPI endpoints; Vite proxies local `/api` requests to the backend. The frontend formats values but does not recalculate business metrics.

Spanish and a light appearance are the defaults. A keyboard-accessible top-right settings menu switches Spanish and English without changing API specialty identifiers. `VITE_DEFAULT_LANGUAGE=en` allows an English build default; session selection takes precedence. The historical chart uses API values and provides a table alternative. It disables ECharts animation under the reduced-motion preference.

## Alternatives and consequences

Vanilla TypeScript adds fewer dependencies but requires more manual component and state management. React and Vite add a build step and maintenance cost but make the selected interactive dashboard easier to organize. ECharts adds a visualization dependency; only the existing historical series is in scope. Browser and accessibility tests exercise the actual client against an isolated PostgreSQL instance, at the cost of requiring Docker and Chromium for the complete suite. No external paid service is required.

The new interface replaces Streamlit as the documented local dashboard. Streamlit remains available for rollback while the same API and PostgreSQL dataset remain intact. Authentication, public deployment, additional charts and laboratory operations require separate work.
