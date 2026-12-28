# ADR 0005: Laboratory discrete-event queue

Status: accepted for spec004 implementation.

Use a compact explicit event queue in Python for the single collection process. It supports priority changes, non-preemption and deterministic boundary tests without a new runtime dependency. SimPy offers mature general-purpose simulation primitives but adds a dependency for a limited process that can be verified directly; revisit the choice when additional concurrent processes make the custom engine harder to maintain. Aggregate descriptive analytics cannot simulate a counterfactual queue, while a closed-form model does not naturally represent the selected scheduling and closure rules. Document synthetic distributions and verify analytically tractable cases; neither engine choice validates the model against a real center.
