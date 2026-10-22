# Live native laboratory inspection

The [room inspector](http://127.0.0.1:8788/room.html?bundle=native-room-live-006)
is connected to the now completed `native-room-episodes-001`. It shows the selected furnished
12 × 10 m laboratory, actual last recorded robot-link/sample poses, the native
command, measured-mass lineage and a separate actual Isaac camera image.

This run uses reference wheel/IK and device controllers. It is not a successful
LLM campaign. Four rooms across two layouts completed two epochs each with
395 passed checks, seven valid archives and one intentional unscored control.
Those workers have exited; their last native records remain inspectable.
For the currently running local-model session, use
[its native camera/evidence wall](http://127.0.0.1:8788/?view=nativeLabs&native=reports%2Fnative-room-model-episodes-001%2Fsession%2Fphysical).
Export a fresh bundle for that session using the command below to bind an orbit
view to its own frozen inputs and current records.
The preceding range workflow 009 completed separately with 118 checks and two
valid archived experiments; its workers have exited.

## Inspect

- Choose laboratory 0 through 3. Each selection reads that world's own pose, epoch,
  command, events and camera; measurements are cleared while its data loads.
- Drag to orbit, right drag to pan, and scroll to zoom. **Whole room** and
  **Robot & recovery** change the human inspection camera.
- **Pause live updates** freezes this view while the experiment continues. The
  displayed pose's age continues increasing. World switching loads one own-world
  snapshot even while paused. Resume to follow subsequent native records.
- Pose, event and camera steps are shown separately. Nothing is interpolated.
  Native recording is lower rate than the physics clock; this is inspection,
  not a real-time video stream.
- Worker identity comes from both OS process command lines, their parent
  relationship and the native session identity. A progress file does not establish
  liveness. An exited worker is labelled explicitly; a native execution failure
  is shown alongside the last recorded pose without fabricating a terminal score.

The room/instrument geometry remains authored in this view. Robot/sample poses
are native observations. Instrument deformation is visible in actual native
camera snapshots; **Inside material** in the separate
[completed four-room replay](http://127.0.0.1:8788/room.html?bundle=native-room-observer-003)
shows its six actual applied mesh/crosshead snapshots per job. The live view does
not invent a deforming preview from the rigid handling proxy.

Last observed mass follows the versioned physical-effect contract: real support
motion or regrasp marks it stale; an observed already-parked `no_effect` leaves
freshness unchanged. A fresh reading can still be biased. This human interface
does not add diagnostics or change the agent's observations, actions or score.

## Launch against another native run

The native worker must first have written `scene.json`, its frozen scene inputs
and actual articulation progress. Use a fresh bundle directory:

```bash
vendor/IsaacLab/.venv/bin/python scripts/export_live_room.py \
  --physical reports/YOUR-RUN/session/physical \
  --output reports/YOUR-LIVE-BUNDLE
python3 scripts/serve_research.py --port 8788 --operator
```

Open `/room.html?bundle=YOUR-LIVE-BUNDLE`. Creating/exporting geometry needs the
CPU USD environment; the running observer's live-state reader uses the Python
standard library and does not start a GPU context. Device control remains in the
existing native command/Gym interfaces, separate from inspection-camera controls.

## Evidence and qualification

```bash
vendor/IsaacLab/.venv/bin/python scripts/qualify_live_room.py \
  --bundle YOUR-LIVE-BUNDLE --output reports/YOUR-LIVE-CHECK
```

`reports/native-room-live-check-006` passed **76 checks** after the CPU observer
was refreshed for nested campaign ownership. At its observation time it checked:
frozen geometry/source bytes, native USD correspondence, own-world pose/command
records, independently verified owner identities and PNG transport. It does not
qualify experiment success or promise the worker remains live afterward.

`reports/native-articulation-channel-001` passed 40 checks on actual support/reset
fixture recordings, including equal-step boundaries and each world's commands.
Recorded-room correspondence reruns and browser review remain separate evidence.
The live API rejects changed frozen assets/configuration, invalid poses and
escaping paths; camera bytes and metadata must be stable before a camera step is
reported. Pose age and loss of process identity remain visible.

All-ten-goal completion, autonomous diagnosis/rehearsal, empirical material fidelity,
plasticity numerical qualification and full-room manipulation generalization remain
open in [the project tracker](expansion-status.md).
