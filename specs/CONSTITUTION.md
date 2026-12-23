# Project principles

These principles record constraints from the project brief, not claims of regulatory compliance.

- Use exclusively synthetic data in the initial implementation. Protect secrets and minimize data; future real-data deployments require separate authorization and validation.
- Support operational decisions only; exclude diagnosis, treatment and individual clinical decision support.
- Keep calculations attributable to reproducible analytical or model services; identify assumptions, uncertainty and limitations.
- Prevent leakage and evaluate predictive models against meaningful baselines with appropriate temporal separation. Synthetic performance is not evidence of real-world effectiveness.
- Prefer simple, maintainable modular architecture and justify material choices; do not assume a paid LLM, distributed services or a particular stack.
- Maintain traceability from specifications to requirements, tests, decisions and evidence. No implementation before spec approval.
- Write public artifacts in professional English and attribute the work as an independent portfolio initiative.
- No unrestricted assistant SQL or arbitrary commands. Do not assert unverified regulatory compliance.
