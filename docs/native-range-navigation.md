# Native range sensing and online transit recovery

Updated 22 October 2026. Native sensor initialization is qualified. Complete recovery is **not qualified**. Attempt `reports/native-room-spatial-range-002` detected the cart and physically detoured, then aborted both episodes before reaching the balance.

The new profile adds an unmapped, collision-active service-cart proxy to a furnished materials room **after** freezing the nominal map. The robot uses actual `PhysXSceneQuery.raycast_all` returns. Collider identities remain private audit fields; the planner receives endpoint cells and exact odometry alongside the nominal room map. It never reads the cart's pose, size or live USD geometry.

A persistent endpoint occupancy map and conservative A* planner guard forward transit. Newly blocked paths trigger a stop command and a revised route. Reference wheel/IK skills still perform physical transport; this is not learned navigation or LLM-authored recovery. Straight undocking and final +X docking retain their separately bounded controllers.

## Sensor and limits

- One ideal horizontal plane at 0.38 m; 180 rays at two-degree spacing, 3 m range, nominal 3 Hz simulation sampling.
- Own robot/sample returns are excluded before nearest external-hit selection. There is no noise, optical model, camera perception, localization uncertainty or moving-object tracking.
- The planner uses 0.1 m endpoint cells, a 0.55 m disk proxy and 0.04 m guard margin. Unknown space is initially traversable; subsequent scans guard the route. Occupancy is persistent; free-space clearing is not implemented.
- The current cart is stationary and absent from the map, not an obstacle driven into the aisle during a trial. Low/overhead obstacles require additional sensing/qualification.
- Physical custody, contacts and scientific validity are independent acceptance checks. A planned path or successful sensor probe does not establish workflow success.

## Evidence and retained failure

`native-range-room-scene-001` passed ten actual sensor checks. Both worlds produced real range returns and cart intersections matching an independent analytic ray–box calculation. Complete workflow attempt `native-room-spatial-range-001` then stopped **before motion** because actual specimen mass readbacks were zero. Its original report/logs are retained.

The inspected SDK setter launches device kernels, copies to pinned CPU buffers and immediately passes those buffers to PhysX. A new initialization helper retains inputs, synchronizes Warp and uses explicit CPU arrays for the documented PhysX model-property calls. It preserves SDK device caches and still requires strict actual mass/inertia readbacks; no value is substituted into a readback. The observed failure is consistent with the asynchronous handoff, but no broader SDK root-cause claim is made.

Fresh probes `native-range-room-scene-002` and `-003` passed 12/14 checks respectively, including correct 8.750/8.264 g body properties. The latter adds journal/observer scan correspondence. SDK setter/tensor API sources and actual scene-query declarations are captured. Software qualification 067 passed 416 tests. The terminal-client regressions replay the actual retained native abort observations.

Attempt 002 used the qualified native execution sources from probe 003. Each robot detected the cart, selected a detour from measured endpoint cells and moved around its left side. As more of the cart became visible, the conservative disk planner found the original station-staging goal occupied and stopped. Both episodes ended unscored after 20,472 shared steps; monitored robot/workstation-contact peaks were zero. A separate 16-check negative-case audit verifies actual ray geometry, prior-observation occupancy, physical displacement, the observed goal refusal and absence of an accepted scientific result. It explicitly does not qualify workflow success.

The SDK exited after terminal episodes, but the old client waited for a first scientific boundary that could no longer occur. Its stuck coordinator was identity-checked and stopped only after SDK absence was confirmed; `interruption.json` records the forced coordinator termination separately from unchanged native reports. Client reset now returns a terminal-before-action result, and impossible boundary waits fail promptly. These changes passed regressions against the actual frozen observations; fresh native qualification of that client path remains open.

Next: measure/qualify an orientation-aware final station approach and rerun the **same cart geometry**, rather than moving it or reducing clearance to force success. The current disk proxy cannot certify that approach. Complete grasp/release custody, fresh weighing, online compression and valid archive outcomes are still required. Numerical material/contact acceptance limits have not changed.

## Reproduce and inspect

Use fresh output directories and the existing GPU lease:

```bash
vendor/IsaacLab/.venv/bin/python scripts/build_sensor_room.py \
  --output reports/my-range-room
vendor/IsaacLab/.venv/bin/python scripts/qualify_range_room.py \
  --room reports/my-range-room --stage scene --output reports/my-range-scene
vendor/IsaacLab/.venv/bin/python scripts/qualify_range_room.py \
  --room reports/my-range-room --stage workflow \
  --scene-qualification reports/my-range-scene/range-scene-audit.json \
  --output reports/native-room-spatial-my-range
```

[Inspect attempt 002](http://127.0.0.1:8788/?view=nativeLabs&native=reports%2Fnative-room-spatial-range-002%2Fsession%2Fphysical). The native wall exposes measured range points, the latest planned path and separate event/outcome evidence. Neither a progress file nor a scan proves worker liveness. Raw per-world scan journals, atomic latest scans and original SDK/API sources remain in the physical output. This is a human observer; these report routes are not agent observations.

Current-source gates for older physical runs reopen after native runtime revisions. Their passed raw audits and readiness snapshots remain historical evidence; hashes are not rewritten to imply execution of new code.
