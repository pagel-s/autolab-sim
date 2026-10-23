# Native scientific agent policy

The new `native_scientist_policy_v2.py` connects an actual local model to the
public scientific-skill interface inside upstream Isaac Lab-Arena. It is an
implementation awaiting its own physical run, not a successful agent result.
The earlier v1 prototype is retained as frozen historical source; its native
body-view and execution-field mismatches are corrected in v2.

## Decision and execution contract

The model receives its objective, all ten registered skills, the current public
observation and its own prior choices. It gets fourteen choices, each with a
64-token response budget. Idle, refused and stop choices consume that budget.
There is no inserted start, diagnostic recovery, retry or finalization. Stop can
explicitly abstain before starting or at a released scientific boundary.

Only the existing bounded motor skills use native poses, contact state and IK.
Those privileged motor inputs are not a perception policy and are not exposed
as scientific ground truth in the model prompt. Actual native body mass,
independent validity evaluation and training rewards remain evaluator-only.

Physics is held at released decision boundaries during the synchronous model
request. Simulation time and inference wall time are different quantities.
This is a decision-stepped environment, not a realtime autonomous controller.
Every response binds the exact world, epoch, public observation, event count
and physics step before and after inference. A stale response is discarded.
The policy verifies the actual native request receipt before acknowledging it.

## Admission requirements

The v2 producer requires the complete passing numerical refinement probe,
constructs its instrument factory explicitly, and freezes the resulting
`numerical-profile.json`. Every assay still performs a new solve on the specimen
physically loaded into that world's instrument. No result is substituted from
the refinement probe.

The producer freezes all existing owned Python sources, exact inputs, tokenizer
sources and actual imported native SDK entrypoints. It uses the Arena runtime's
Isaac Lab submodule, rather than the different CPU/USD environment's SDK. Native
body mass and inertia are read from the actual `root_view` before and after.
The actual action decimation, timestep and imported module paths are recorded.

The admission chain is numerical refinement → complete reference workflow →
explicit interface qualification → real model episode. Do not run v2 as a
qualified preset until those prerequisite results exist and pass. Its producer
is `integrations/arena/qualify_native_scientist_v2.py` and accepts
`--profile-probe`, `--model-service`, `--required-qualification` and `--output`.

## Independent assessment

The v2 assessor reconstructs arbitrary actual choices, idle and refusal receipts,
observation prefixes, terminal or unresolved outcomes, every wire/token pair,
physical custody, fresh material traces and actual RewardManager returns. A
successful process exit is separate from scientific validity. Budget exhaustion
does not execute an extra action to obtain a better result.

The five driver tests exercise actual policy/actor methods with SDK construction
stubbed: boundary holds, exact action delivery, idle, refusal, mismatched receipts
and inactive worlds. They qualify those software boundaries only. Physical
validation and a real local-model outcome remain separate pending evidence.
