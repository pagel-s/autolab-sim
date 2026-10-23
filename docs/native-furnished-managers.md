# Native Arena furnished laboratory managers

This development composes the furnished materials room, mobile articulation,
instrument action term, joint action terms, observations, scientific lineage and
reset events in the upstream `IsaacLabArenaManagerBasedRLEnv`. This is a separate
integration from the complete laboratory workflow that currently runs through
the external physical-session interface.

Each cloned scene contains the 12 × 10 m room with preparation, balance,
compression and archive workstations. The bounded native task starts the robot
at the measurement dock and the specimen on the balance. It exposes twelve
action dimensions:

| Group | Dimensions | Meaning |
| --- | ---: | --- |
| Instrument | 1 | Integer command: idle, inspect support, withdraw support, reweigh, accept |
| Wheels | 2 | Left/right joint velocity targets |
| Arm | 7 | Panda joint position offsets |
| Gripper | 2 | Finger joint position offsets |

Public observations include real contact-derived instrument readings, current
reading lineage, robot odometry and joint positions. The scientific completion
predicate independently checks load sharing, mass accuracy, speed, freshness
and acceptance. Ground-truth specimen mass belongs to the evaluator.

## Qualification evidence

The first source-frozen attempt,
`reports/native-furnished-manager-001` (owned job 046), **failed**. The native
manager/articulation composition and balance predicate ran, but the room lacked
a physical ground plane: the robot fell instead of translating. Eight successful
balance episodes did not establish a working mobile robot, and the global
episode count did not establish two episodes in each world. Both failures remain
visible in the preserved evidence.

The first differential experiment,
`reports/native-furnished-manager-isolation-001` (owned job 050), preserved the
same freefall and then failed because Gymnasium's wrapper does not forward the
native partial-reset keyword. Its worker's zero exit did not qualify the
experiment: the SDK shutdown path swallowed the pending exception, while the
parent assessor refused the incomplete evidence. No physical success is claimed.

The second attempts, `reports/native-furnished-manager-002` (job 064) and
`reports/native-furnished-manager-isolation-002` (job 065), repaired the ground,
wheel travel and unwrapped reset API. They independently exposed a further
measurement-lineage bug: an accepted reading survived a new episode. Arena's
configuration composition copies declared dataclass fields; the scientific reset
event had been added only to a configuration instance and was dropped. Eight
global successes therefore came from episode counts `[1, 3, 1, 3]`, rather than
two fresh episodes per world. Both failed qualifications remain preserved.

**The third attempts pass:** `reports/native-furnished-manager-003` (job 080)
passes 13 checks and completes eight actual native episodes, exactly two in each
world. `reports/native-furnished-manager-isolation-003` (job 081) passes 30
independent control/intervention/reset checks. Versioned `furnished_manager_v3.py`
explicitly clears the selected scientific interface inside the declared room
reset event, with raw before/after records. All four robots remain grounded and
translate approximately 49–51 mm; wheel, arm and finger joints move in every
world. A selected reset clears its mass and acceptance while preserving a
neighbor's current reading and physical state.

The differential experiment retains the ordinary GPU lease and records:

1. Actual robot poses, joint states, runtime joint names and motor commands.
2. Wheel-driven translation plus wheel, arm and gripper movement in every world.
3. A support withdrawal in one selected world that physically lowers its
   support and invalidates its previously accepted balance reading.
4. Neighbor supports and measurement lineages before and after that command.
5. An explicit selected-world reset, including all named physical states and
   reading lineages before and after reset.
6. Evidence that a current neighboring measurement survives the selected reset,
   and that the selected world's state returns to its own defaults without
   advancing physics or moving its neighbors.

The producer saves raw finite evidence before SDK shutdown. The parent waits for
the worker's unsignalled zero exit and runs
`integrations/arena/furnished_manager_audit_v2.py`, which recomputes the checks and
verifies frozen input and source digests. The assessor does not trust a producer
`passed` flag. Seven focused software tests reject missing gripper movement,
neighbor teleportation, cross-world lineage clearing, unintended support motion
and failure to invalidate an accepted reading, including the actual observed
freefall condition. These tests are not physical
qualification.

## Running another immutable attempt

Use a fresh output directory and the owned-command launcher. The runtime already
has human approval for the NVIDIA Omniverse EULA.

```bash
OMNI_KIT_ACCEPT_EULA=YES vendor/IsaacLab-Arena/.venv/bin/python \
  scripts/run_owned_command.py --output reports/OWNED-ATTEMPT/command -- \
  vendor/IsaacLab-Arena/.venv/bin/python -u \
  integrations/arena/qualify_furnished_manager_isolation_v3.py \
  --output reports/FRESH-NATIVE-CONTROL-ATTEMPT --num-envs 4
```

Do not edit a captured source or input while its owned job is queued or running.
Keep failures and use a new output directory after any repair.

## Boundaries and next extension

A successful bounded control/reset qualification does **not** qualify full native
transport → compression → archive execution, a learned robot policy, perception
based docking, arbitrary layouts, collision safety or empirical instrument
fidelity. The existing full physical workflow retains its separate evidence.
The separate full native workflow development and its actual qualification
status are described in [native-furnished-workflow.md](native-furnished-workflow.md).
