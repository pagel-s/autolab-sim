# Flexible benchmark architecture

A workflow is a dependency graph over capabilities, not a list of hard-coded instrument coordinates. A layout binds device instances to metric poses. A device definition declares accepted labware, load frames, gates, jobs and result types. An asset holds visual/collision geometry and physical joints. A backend maps skills to robot controllers and returns evidence. A scientific outcome provider supplies recorded data or a validated surrogate. These are independently replaceable.

Current configurations demonstrate two DAGs using the same identity, transfer, scheduling and result contracts. The Python contract runner is an executable specification, not a physics simulator. It rejects incomplete transfers, occupied destinations, missing dependencies, incompatible labware, premature job results and mismatched sample/result IDs. Its explicit contract-test mode accepts test-fixture evidence. The production adapter must be trusted code; agents cannot manufacture evidence or readiness flags. Physical evidence must come from pose/contact/settling checks after a skill executes. Custody changes only after verification.

Timing: instrument jobs use a scientific clock; robot movement uses physics time. Only fast-forward an instrument interval when no physical interactions are active. Keep all clock conversions in logs. Incubator history must eventually check actual accumulated temperature exposure, not just a timer.

Observability: evaluator truth (identity, faults, exact pose and reference outcome) stays outside agent observations. Support structured and RGB/depth tracks separately, with the same executable skills and budgets. Never score privileged ground-truth access as visual reasoning.

Extensions: add specimen printing, assay preparation, mobile navigation, new instruments or experiment selection by adding capabilities and providers. Manipulation skills can change from scripted to RL policies without replacing workflow semantics. A new scientific domain should not require another world-state implementation.

Initial evaluation: nominal, pose variation, misloading, occupied target and uncertain identity. Report completion, identity accuracy, collisions, retries, simulated time and recovery separately. A recovery can succeed without rewarding unsafe collisions. Define feasible reset states and held-out seeds before comparing agents. No trained policy or end-to-end embodied baseline is available yet.
