# Different furnished laboratories in one native GPU simulation

Updated 22 October 2026. Four native world assignments passed 29 initialization checks, then completed four valid archived experiments with 269 full-workflow checks over 96,000 shared physics steps.

The [independent room-episode qualifier](independent-room-episodes.md) now connects
these furnished assignments to two epochs per world and an explicit unscored
budget-control episode. It passed **395 checks**, with seven valid archives, one
intentional unscored episode and four physical resets preserving active siblings
over **192,208 shared steps**. Monitored workstation-contact peaks were zero and
owned workers exited cleanly. Independent model validation is running separately.

## Implemented environment

The bundle contains four furnished 12 × 10 m rooms: compact/BCC, distributed/Schwarz-P, compact/Schwarz-P and distributed/BCC. Each has its own robot articulation, collision geometry, balance support, guarded compression instrument, sample identity, camera and scientific command channel. Four ports are connected per room: preparation → weighing → compression → archive. Other present workstation processes remain unconnected.

The scene loads assigned USD files through `MultiUsdFileCfg`, uses sequential clone assignment and disables homogeneous physics replication so PhysX parses each actual geometry. Routes, docking targets, balance geometry, actuators, instrument cameras and specimen parameters follow each world's network. Handling uses privileged odometry/IK and rigid specimen envelopes; the separate Newton process owns porous free-node deformation/contact.

The runtime records the installed SDK's actual clone mask/source rows and snapshots relevant SDK modules. The SDK in use is `vendor/IsaacLab-Arena/submodules/IsaacLab`, whose clone-plan API differs from the separate developer checkout at `vendor/IsaacLab`. Actual post-settling body poses, SDK masses/inertias and native images are checked against each world's frozen network/USD. Explicit retained pose tensors declare initial state before simulation; no specimen poses are injected during transport/recovery. The completed multi-episode qualification verifies resets at each world's own layout while siblings remain active.

## Reproduce

Use prepared runtimes, the accepted simulator EULA, fresh outputs and one GPU job at a time. The observer may stay open.

```bash
vendor/IsaacLab/.venv/bin/python scripts/build_room_worlds.py \
  --rooms reports/native-room-variant-compact-template-004 \
          reports/native-room-variant-distributed-template-004 \
          reports/native-room-variant-compact-template-004 \
          reports/native-room-variant-distributed-template-004 \
  --architecture-indices 0 1 1 0 --output reports/my-room-worlds
vendor/IsaacLab/.venv/bin/python scripts/check_room_worlds.py \
  --bundle reports/my-room-worlds/worlds.json --output reports/my-room-worlds-static
vendor/IsaacLab/.venv/bin/python scripts/qualify_room_worlds_scene.py \
  --bundle reports/my-room-worlds/worlds.json --output reports/my-room-worlds-scene
vendor/IsaacLab/.venv/bin/python scripts/qualify_room_worlds.py \
  --bundle reports/my-room-worlds/worlds.json \
  --scene-qualification reports/my-room-worlds-scene/scene-audit/qualification.json \
  --output reports/native-room-spatial-my-worlds
```

Bundles have explicit ordered world IDs and hash all contained scene/network files. Device, sensor, material and robot semantics remain common across these translated room-family variants. Architecture assignments have unique specimen identities. The workflow launcher requires its exact bundle and current execution sources to match a passed scene/body audit, then freezes its own inputs through `NativeLabSession`. Arbitrary rooms, rotations and different device capabilities are not automatically supported.

## Evidence and preserved failures

- `native-room-worlds-static-002`: 18 construction checks passed. Source room checks are recorded separately. Construction does not establish robot success.
- Scene 001 failed clone readback because the inspected checkout API differed from the installed SDK. The failed report/source bytes are retained.
- Scene 002 returned `scene_passed`, but its independent 29-check assessment **failed**: world 1/3 dynamic instrument bodies used first-room initialization coordinates. Its original simulator report is preserved.
- Scene 003 exited without a terminal qualification or diagnostic output. Its absence was verified; exit code/cause are unknown. `interruption.json` explicitly says no qualification was reconstructed. The startup failure is not claimed fixed.
- `native-room-spatial-heterogeneous-scene-004`: explicit per-world initialization passed all 29 checks, including actual body/geometry assignment, SDK masses/inertias, images, clone rows and SDK source hashes. The coordinator captured SDK return code zero and clean shutdown. This does **not** qualify workflows.
- Software qualifications 058/059 passed 406 tests each. Existing-room re-audits still accepted the previous reference run and retained the model campaign's two unscored outcomes; original executed evidence/audits were not overwritten.
- `native-room-spatial-heterogeneous-001` started at **10:57 UTC on 22 October**. Four public reference controllers completed preparation, handling, weighing, own-room routing, guarded 3D compression and archive jobs. All four archived outcomes were independently valid; 269 checks passed, with zero monitored robot/workstation contacts. The SDK returned zero and owned shutdown was verified. Reference skills do not establish autonomous model success.

The scene coordinator captures actual child exit status, including startup without a simulator report. GPU ownership/parent-death cleanup and observer operation remain separate from individual clients. A missing process, not a poll timeout, establishes that a worker stopped.

The [orbitable room observer](native-room-observer.md) now exposes all four frozen rooms, recorded positions and native applied material snapshots; 128 correspondence checks passed. Software qualification 062 passed 410 tests.

## Inspect and remaining scope

[Open the four-room run](http://127.0.0.1:8788/?view=nativeLabs&native=reports%2Fnative-room-spatial-heterogeneous-001%2Fsession%2Fphysical). Cards identify layouts; select all labs or focus one. Completed jobs expose native instrument images/readouts and exact solver-node orbit replays. This operator is human access to evaluator evidence, not agent observations. Worker liveness is checked independently of progress files.

The workflow auditor combines command/custody/science checks with clone/body assignment, exact own-room routes, all three deposits and sampled clearance from declared obstacles. Per-step contact monitoring is separate and bounded. Acceptance requires four valid archive outcomes; scene passes cannot close it.

Useful model-selected rehearsal/revision, successful independent scientific actors, full mobile Arena integration, perception-based docking, broader obstacle recovery, additional functional instruments, calibrated materials, fracture/fluidics and biology extensions remain active hackathon work. Bounded heterogeneous resets and the separate range/cart workflow are now qualified. No learned policy, empirical fidelity, discovery or rehearsal benefit is claimed.
