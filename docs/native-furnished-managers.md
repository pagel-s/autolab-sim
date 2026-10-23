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

The first source-frozen attempt is
`reports/native-furnished-manager-001`, supervised by owned job 046. It uses the
upstream policy runner for eight episodes across four furnished worlds. The
reference policy operates the instrument and exercises the motors. Until its
terminal owner receipt and qualification result exist, it remains pending.

The stricter differential experiment is
`reports/native-furnished-manager-isolation-001`, supervised by owned job 050
after job 046 exits. It retains the ordinary GPU lease. It records:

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
`integrations/arena/furnished_manager_audit.py`, which recomputes the checks and
verifies frozen input and source digests. The assessor does not trust a producer
`passed` flag. Six focused software tests reject missing gripper movement,
neighbor teleportation, cross-world lineage clearing, unintended support motion
and failure to invalidate an accepted reading. These tests are not physical
qualification.

## Running another immutable attempt

Use a fresh output directory and the owned-command launcher. The runtime already
has human approval for the NVIDIA Omniverse EULA.

```bash
OMNI_KIT_ACCEPT_EULA=YES vendor/IsaacLab-Arena/.venv/bin/python \
  scripts/run_owned_command.py --output reports/OWNED-ATTEMPT/command -- \
  vendor/IsaacLab-Arena/.venv/bin/python -u \
  integrations/arena/qualify_furnished_manager_isolation.py \
  --output reports/FRESH-NATIVE-CONTROL-ATTEMPT --num-envs 4
```

Do not edit a captured source or input while its owned job is queued or running.
Keep failures and use a new output directory after any repair.

## Boundaries and next extension

A successful bounded control/reset qualification does **not** qualify full native
transport → compression → archive execution, a learned robot policy, perception
based docking, arbitrary layouts, collision safety or empirical instrument
fidelity. The existing full physical workflow retains its separate evidence.
The next native task extension should add contact-verified pickup and placement
using these same managers, with fresh episode-level custody and scientific
validity assessment. It must execute in the actual native scene rather than
report the external workflow as if it had already been ported.
