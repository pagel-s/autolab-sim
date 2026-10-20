# Balance-support Arena task — runtime qualification pending

The task follows upstream `LiftObjectTask`, `TaskTerminationCfg`,
`CompletionCriteria` and `SuccessRateMetric` at commit
`dc775643623c501a755fa372613051a06733ee0b`. It accepts scene and reset/event configs,
so the task does not hard-code a particular robot or recreate Arena's evaluator.

A scene must provide a rigid `sample`, and a `sample_contact` sensor with filters
ordered `[pan, external_support]`. Its controller must manipulate the support or
sample physically. Contact sensing must be activated on the sample. An external
support contact above 1 mN, a pan load error above 5%, or sample speed above 1 mm/s
prevents success. Those are benchmark tolerances, not device specifications.

Authoring/syntax checks are complete. Required before claiming compatibility:

1. Assemble the supplied fixture geometry as Arena assets and choose an embodiment.
2. Build/reset through the actual pinned Arena factory and evaluator.
3. Demonstrate a valid intervention and a negative control; test independent resets.
4. Measure throughput at supported batch sizes and retain evaluator outputs.
5. Add measurement freshness/acceptance metrics for a scientific-agent benchmark.

The physical force predicate alone is not a scientific conclusion metric. No
runtime import, upstream evaluation, Arena compatibility or policy success is
claimed. The current host cannot access its Docker daemon; do not bypass this
by silently changing the qualified Isaac environment.
