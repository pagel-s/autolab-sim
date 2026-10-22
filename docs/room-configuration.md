# Configurable native laboratory room family

Updated 22 October 2026. The distributed variant passed complete native workflow and physical-detour qualification; compact remains statically checked only.

## What is configurable

`configs/rooms/*.room-layout.json` declares XY offsets for preparation, weighing, compression and archive ports, plus physical aisle obstacles. The compiler moves the whole workstation and its associated load sensor, guard, crosshead and dock marker together. Sample geometry, synthetic material parameters, instrument capabilities and scientific scoring are retained.

The first family uses four unrotated +X-facing ports in the furnished 12 × 10 m laboratory. Preparation and robot initialization remain fixed; the other three ports can translate by up to one metre per axis. Heights/rotations and arbitrary equipment arrangements are not supported. Every new arrangement needs physics qualification; a valid JSON file is not evidence of successful robot execution.

| Configuration | Main difference | Current construction |
|---|---|---|
| Compact | Weighing/compression/archive move to different X positions and 1.7 m row spacing | 18 static checks passed |
| Distributed | Wider/longer route, different X positions, and a stationary aisle-equipment box proxy | 18 static, 51 full-room integration and 23 layout/detour checks passed |

Both retain the four-port workflow and the existing diagnostic return routes. They do not invent unsupported instrument handoffs. This is a family compiler, not an arbitrary-room or learned-policy claim.

## Actual geometry and route planning

`labenv/room_layout.py` validates the configuration and computes visibility-graph routes. `scripts/build_room_variant.py` translates the USD bodies and regenerates route commands. The map comes from actual collision primitive bounds in the frozen scene, including declared cart geometry under the monitored room-shell body. It does not rely on inherited display extent hints.

The navigation map covers the base-height slice, 0.03–0.65 m. Transit uses a declared 0.55 m circular clearance proxy and a 20 mm corner buffer. Straight +X dock corridors use 0.40 × 0.36 m half-extents. These engineering proxies and analytically clear commanded paths do not prove arm clearance or robust tracking. Per-step native contact monitoring, grasping, custody and complete physical execution remain necessary.

The distributed weighing-to-compression route is about 5.76 m and detours around the declared obstacle. It is a stationary conservative box proxy for aisle equipment, not a movable cart model. Compact compression-to-archive routing also avoids a bench corner. These are offline routes from declared configuration geometry. Unexpected-obstacle sensing and online replanning remain open.

## Build, check, execute, audit

Current optical base `native-detailed-room-template-004` changes only the guard's preview-surface opacity/roughness, preserving all collision shapes and physical material bindings. It addresses excessive frosting visible in the first detailed native camera. Its native visual review is separate from construction checks.

```bash
vendor/IsaacLab/.venv/bin/python scripts/build_room_variant.py \
  --source reports/native-detailed-room-template-004 \
  --layout configs/rooms/distributed.room-layout.json \
  --output reports/my-distributed-template
vendor/IsaacLab/.venv/bin/python scripts/check_room_variant.py \
  --room reports/my-distributed-template --output reports/my-distributed-static
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/qualify_spatial_room.py \
  --room reports/my-distributed-template --num-worlds 2 --stage workflow \
  --strain 0.08 --probe-limits --output reports/my-distributed-workflow
vendor/IsaacLab/.venv/bin/python scripts/audit_room_variant.py \
  --run reports/my-distributed-workflow --template reports/my-distributed-template \
  --output reports/my-distributed-layout-audit
```

Use fresh output directories. Preserve failed attempts. Do not alter the source/template of a live native process. The ordinary room audit verifies physical/scientific execution and display/solver evidence. The additional layout audit binds the actual frozen scene to its compiled configuration, checks exact delivered waypoints and observed arrivals, and inspects the recorded cart detour. Its trajectory clearances are sampled evidence; they do not replace the separate per-step native contact monitor.

## Evidence and remaining scope

- Six focused layout tests passed: preserving device/material contracts, rejecting unsupported inputs, detecting thin obstacles continuously, refusing blocked paths, maintaining docking corridors and not adding fictional instrument ports.
- Software qualification 055 passed 395 tests on the final recorded compiler, optical helper, readiness and observer source set.
- Template/static versions 001–003 retain development history. Version 004 uses the clearer guard base.
- The previously completed architecture workflow passed 45 full-room checks. The detailed-frame workflow is evaluated separately; neither pass is automatically a pass for these new layouts.

These configurations prepare reusable development/evaluation variations. They do not yet demonstrate model-selected rehearsal benefit, perception-based docking, unexpected-obstacle recovery, arbitrary layouts, empirically calibrated material prediction or learned general manipulation. All ten hackathon workstreams remain active.

Completed distributed physical run: `reports/native-room-spatial-variant-distributed-001`, launched at 09:16 UTC on 22 October with template `native-room-variant-distributed-template-004`. Both worlds completed preparation → weighing → guarded compression → archive with valid science over 95,240 shared physics steps. The 51-check core audit and additional 23-check layout audit passed; both owned workers exited normally. Each recorded detour reached the compiled waypoints, with at least 0.566 m sampled base clearance from the obstacle and zero monitored robot/workstation-contact peaks. These are reference-controller results. Heterogeneous layouts in the same native GPU batch remain a further required development step.
