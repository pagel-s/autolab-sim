# Explicit scientific control in native laboratory worlds

The native action interface separates scientific choices from the engineering
reference motion controller. Each world accepts one registered integer skill per
Arena action step. An action may start a physical operation, be refused, or stop
the episode unresolved. Idle leaves the physics integrating; it adds no hidden
scientific plan or recovery.

**Status:** CPU protocol, observation-leakage, ordering and reset-auditor tests
pass. Fresh physical qualification 002 refused before physics because full-workflow 004
failed its solid-assay numerical quality gate. A new profile/full-workflow
qualification is required before a fresh interface attempt. Neither
implementation nor queue admission establishes successful physical execution.
The qualifying actor is a declared engineering reference, not an LLM or learned
policy. Real model validation is a separate next stage after this boundary passes.

| ID | Request | Consequence |
|---|---|---|
| 0 | Idle | Integrate the worlds without a new scientific operation |
| 1 | Start delivery | Real pickup, mobile transport and balance deposit |
| 2 | Weigh | Contact-derived balance reading at verified balance custody |
| 3 | Inspect support | Acquire the public external-support force observation |
| 4 | Withdraw support | Physically move the declared support and invalidate old measurements |
| 5 | Transfer to balance | Real manipulation and navigation over an available declared route |
| 6 | Transfer to compression | Real loading at the compression workstation |
| 7 | Compress at8%strain | Fresh bounded Newton nonlinear-elastic job after physical loading |
| 8 | Accept and archive | Require current mass/completed assay, then physically archive |
| 9 | Stop unresolved | Explicit unscored unresolved termination, distinct from invalid acceptance |

The JSON observation exposes readiness, observed custody, measurement identity
and currentness, acquired support force, assay result/provider scope, latest
request acknowledgment/refusal and last actual physical completion. It excludes
true body mass, evaluator validity, reward and future cases. A current measurement
can still be inaccurate. Support observations become stale after support revision
or later custody transitions.

The16-field vector and station/status/reason registries are declared in
`labenv/native_skill_protocol.py`. The actual Arena ObservationManager supplies
that vector. Missing observations require their presence/currentness flags;
zero placeholders are not measurements. Refusing an in-flight request cannot
erase completion of the operation already running.

Qualification uses the explicit sequence
`[1,8,7,2,3,4,2,6,7,8]`: two premature requests must be refused without executing
an acceptance or assay, then the reference requests the declared diagnostic
workflow. Two worlds each execute two independently reset episodes. Independent
assessment reconstructs each pre-action public observation from its exact event
prefix, not a potentially ambiguous same-step timestamp. It also checks actual
native scene registration, all underlying physical evidence, selected-world
clearing and neighboring control/scientific state preservation.

Latest files:

- `integrations/arena/furnished_interactive_workflow_v2.py`
- `integrations/arena/qualify_furnished_interactive_v2.py`
- `integrations/arena/furnished_interactive_audit_v2.py`
- `reports/native-furnished-interactive-002/admission.json`
- `reports/native-furnished-interactive-002/qualification.json` when terminal

The full application Python inventory is frozen before waiting. Four upstream
SDK entrypoints and all derived/template/network/plan inputs are separately
hashed. A changed captured file refuses execution. Use fresh output directories;
do not alter captured implementations to repair an admitted attempt.

This interface supports later independent policies and scientific agents. It
currently retains bounded reference odometry/IK, fixed qualified routes and a
rigid handling proxy; general learned manipulation and empirical material
prediction remain open.
