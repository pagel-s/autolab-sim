# Native range sensing and online transit recovery

Updated 22 October 2026. Native sensor initialization and the bounded complete
recovery workflow are qualified. Scene 013 passed 23 native checks; complete
attempt 009 passed **118 checks**, with **two valid archived experiments over
134,184 shared physics steps**, zero monitored workstation-contact peaks and
clean owned shutdown. Both robots completed sensor-selected cart detours,
diagnostic reweighing and guarded 3D compression. Masses changed from
3.23 → 8.75 g and 3.05 → 8.26 g. These are reference controllers, not autonomous
LLM recovery or moving-obstacle perception. Earlier unsuccessful attempts remain
retained and unscored.

## Current version-4 development

Attempt 006 ended after 94,032 shared steps. Both worlds completed range-selected
detours, fresh weighing and reverse departures. World 1 then refused compression
docking after its two correction passes: the final lateral error was about 1.758 mm,
above the unchanged 1.5 mm limit. World 0 reached the compression loading target,
but failed its 180 mm arm-retraction target by 57 mm before deposit verification
or an assay. Its actual specimen centre was close to the pad target; that alone
does not establish loaded/released custody. The worker exited with code 1 and the
coordinator also stopped. The original incomplete episode is not given a fabricated
scientific score. `reports/native-range-failure-review-002` binds the failure review.

Version 4 replaces correction quarter-turns with a small-angle, 25 mm forward and
return manoeuvre. Every live position still requires a clear rotation disk. The
50 mm anchor region, two-correction budget, 1.5 mm lateral and 0.006 rad settled
heading limits are retained. Odometry/kinematic-slip tests passed; this is not a
native physical pass. Template 008 configures 140 mm placement retraction and
pickup approach, reusing the loading-approach offset that actually succeeded. Instrument/sample
geometry, the cart, corrected dock and collision guard remain unchanged.

Attempt 007 stopped after 45,696 shared steps: very small turn commands did not
complete its second alignment manoeuvre. A bounded 0.06 rad/s minimum angular
command now addresses the observed low-speed stall while preserving the 4 mrad
phase threshold and existing final limits. Scene 012 passed 23 native checks.
Attempt 008 physically completed both measurement-station alignments below
0.13 mm lateral error, diagnostic reweighings and both guarded GPU compression
jobs. Archive transport then exposed a different defect: a backward/lateral
waypoint was admitted to the forward-only aligned skill. Both robots could not
advance in that mode. Development explicitly stopped the owned run after 113,037
shared steps, before timeout; no terminal scientific success is fabricated.
The preserved run and `native-range-failure-review-003` bind that diagnosis and
48 independent checks on the two actual process jobs. Full recovery/archive
remained unqualified at that attempt; the later 009 run closes this bounded gate.

The shortcut now requires actual forward +X reachability under the existing
heading/lateral tolerances. Clearance of a fixed-heading swept footprint alone
does not establish differential-drive reachability. The actual retained scan and
waypoint now produce a rotation-clear approach anchor in the regression test.
Scene 013 passed 23 native checks on the repaired sources; full attempt 009 then
passed the complete workflow. The template, cart and 40 mm guard are unchanged. No failed attempt has
been rescored.

Source changes reopen current-source physical gates. Native progress now records
actual root/link/sample poses through manipulation. The [live room inspector](live-native-room.md)
displays those poses, own-world commands and separately timestamped native camera
evidence; the current four-room inspector's point-in-time correspondence assessment
passed 76 checks. Software qualification 090 passed 493 tests on unchanged sources. Inspection and software
checks do not establish complete native workflow success.

## Current version-3 qualification

Full attempt 005 completed the sensor-selected detour, observed-turn compensation,
aligned approach, both actual balance deposits and diagnostic support withdrawal /
fresh reweighing. It then aborted on departure before compression. Both outcomes
remain unscored after 53,024 shared steps; its 65-check workflow audit failed, with
58 individual checks passing. SDK/session shutdown was clean. This is successful
execution of those intermediate operations, not a successful complete experiment.

Version 3 adds a guarded straight reverse departure to an observed rotation-clear
anchor before turning. It also uses frozen individual collider heights for known
benches, matched to each measured self-collider height. Unknown range cells still
block the full robot envelope: no hidden cart height or shape reaches planning.
The known map is frozen before adding the cart and independently checked against
the executed template. Turning still uses the full measured rotation disk.

The 3D check also exposed a port-definition issue: the former compression dock
left about 35 mm between a stabilizer and the fixed pedestal, below the preserved
40 mm guard. In template 005 the commanded dock and its visual marker move 20 mm
backward. The instrument, specimen target and cart do not move. Routes are
recompiled. This is an explicit configuration correction requiring new physical
qualification, not a pass for the original port configuration.

Scene 008 passed **23 native initialization checks**, including the complete
known-collider height map and its exclusion of the cart. Software qualifications
073/074 passed 437 tests. Full attempt `native-room-spatial-range-006` subsequently
failed as recorded above. Complete recovery, compression and valid archive outcomes
remain unqualified for the range-driven configuration.

## Measured-footprint approach development

The opt-in version-2 planner now derives its rotation envelope from all 22 actual
robot collision shapes, including instance-proxy arm meshes and stabilizer
corners. Native articulation link poses transform those bounds; a carried sample
is included during transport. Turns use at least the enclosing measured radius
(approximately 0.624 m in the parked probe), never a smaller circle chosen to fit.
Straight +X station approaches use a separate footprint envelope over the complete
±0.02 rad yaw interval, with the original 0.04 m guard margin. A rotation-clear
anchor must precede a turn; an already aligned robot can continue straight.
Persistent endpoint cells are 0.01 m while the transit search grid remains 0.1 m.
The controller must refuse an occupied approach or a heading outside its envelope.

The cart centre, dimensions and nominal map are unchanged. The same cart collider
now belongs to a fixed kinematic rigid body so native GPU contact filters can
monitor it explicitly. Its engineering mass is 30 kg; the kinematic body is not
driven or moved. Its geometry is still unavailable to the planner. Range journals
also retain actual link/root/sample poses and the derived self-collision envelope.
That records real articulated states at range-sampling instants; the old room
observer has not yet been extended to display those states.

Scene 004's worker exited normally, but its independent audit failed on exact
equality of clone-local floating-point transforms (differences around 1e-15 m).
The log also exposed unsupported contact filtering of a static cart. Both failures
are retained. Geometry identities remain exact; the auditor now permits only an
explicit 1e-12 m absolute arithmetic tolerance for transformed own-shape corners.
Scene 005 passed **22 native checks** with supported cart filtering, independently
matched self-collision geometry, actual range/link poses and clean shutdown.
Complete workflow attempt `native-room-spatial-range-003` stopped after 21,408
shared steps: both robots detoured and selected an aligned route, then refused
its corridor after millimetre-scale anchor drift during turning. Its 63-check
workflow audit failed; neither episode reached the balance. Independently
recomputed sampled self-collider/cart clearances were at least 0.148 m, and
monitored robot/workstation contacts were zero. Both episodes remained unscored.
The SDK exited normally and the repaired terminal-before-action client also
returned cleanly; no coordinator kill was needed. This physically verifies that
client repair without qualifying successful recovery.

Attempt 004 added a bounded lateral correction, heading alignment and settling
phase. It stopped after 35,544 steps when both worlds exhausted the two-correction
budget; its original failed 63-check audit is retained. The recorded near-90° to
near-zero-heading transitions shifted the base laterally by approximately 4.3–6.5
mm. [The raw-journal analysis](../reports/native-alignment-review-001/analysis.json)
records those actual observations, not an inferred scientific result.

The new revision estimates each robot's turn displacement from its own observed
before/settled positions and compensates the next lateral target. It retains the
0.05 m anchor-motion bound, two-correction limit, 0.02 m compensation bound,
geometry-derived rotation disk and 0.04 m guard margin. No cart metadata reaches
this feedback controller. Native phase events record its observations and target
changes. Software qualification 070 passed **428 tests** on unchanged sources,
including an observed-turn-drift regression. Scene 006 passed 22 checks under the
preceding controller; scene 007 passed a fresh 22-check initialization qualification
for this revision. Full attempt `native-room-spatial-range-005` subsequently
completed detour, alignment and fresh reweighing, then stopped on departure;
its failed complete-workflow audit is retained. See the version-3 section above
for current attempt 006.
The historical version-1 results below retain their original contracts.

## Inspect actual articulated states

[The new robot replay](http://127.0.0.1:8788/room.html?bundle=native-room-observer-004)
places the original robot visual meshes using actual recorded native link poses.
Choose **Robot & recovery**, scrub the discrete states and switch laboratories.
World 0 has 163 samples; world 1 has its own 162. These come from retained failed
attempt 003, which stays explicitly marked unsuccessful and unscored. No new
physics, interpolation or unrecorded manipulation is shown. Its 44-check observer
correspondence qualification does not promote the failed workflow to success.
The existing four-room successful-workflow view remains separate.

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
