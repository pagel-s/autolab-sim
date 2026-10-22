# Inspect actual model decisions inside the furnished laboratory

Open [the four-room decision replay](http://127.0.0.1:8788/room.html?bundle=native-room-model-observer-001).
It connects the completed local 4B run to the actual frozen 12 × 10 m laboratories,
recorded robot articulation and native device responses. It launches no model or
physics. Keep the local observer service on port 8788 running.

Select a laboratory and a decision. The panel shows the original public explanation,
selected command and native operation result. Expand **Exact public observations**
to see what that decision received. Statements remain verbatim even when wrong.
For example, world 0, episode 0, decision 3 describes the specimen as ready for
compression; its actual request was refused because the specimen remained at the
balance rather than the loaded compression port.

**Show recorded pose before result** selects the latest recorded link pose in
that same world and epoch, at or before the native completion step. The clock
shows both steps. They need not match: world 0's decision-3 result is at step
25400; its preceding pose is at 25344. Scrubbing updates the displayed-pose clock
without moving or relabelling the selected decision. Decision wall-clock and
simultaneous inference/pose alignment are not inferred.

Choose **Whole room** for the furnished environment or **Robot & recovery** for
the recorded arm/base. Each world retains its own episode contexts and outcomes.
The sidebar scrolls independently to keep the room visible beside explanations.

## What is qualified

- `native-room-model-episodes-001/room-episode-audit.json` remains the original
  649-check historical execution/provenance assessment: eight contexts, zero
  completed tasks and eight unscored budget failures. It has not been reauthored
  or promoted to scientific success.
- `native-room-model-observer-001/manifest.json` binds the original audit,
  captured auditor sources, agent records, frozen rooms and discrete poses.
- `native-room-model-observer-check-002/qualification.json` independently checks
  the projection, including original explanations, own-world/epoch public inputs,
  delivered commands, result steps and separate operational/valid/invalid/unscored
  counts. Observer correspondence is not a new workflow result.
- `native-room-model-observer-mutations-001` attempts rehashed false choices,
  explanations, result steps and scientific outcomes. Its separate assessment
  must reject them; metadata hashes alone are insufficient.

The model export requires original passed execution integrity. An incomplete run
requires explicit `--include-unsuccessful`; its manifest uses
`audited_incomplete_workflow_record`. The older failed-audit evidence mode remains
distinct as `unsuccessful_terminal_record`. Neither becomes a passed experiment.

## Export another completed run

From the repository root, using fresh output directories:

```bash
vendor/IsaacLab/.venv/bin/python scripts/export_room_observer.py \
  --physical reports/my-completed-run/session/physical \
  --include-unsuccessful --output reports/my-room-observer
vendor/IsaacLab/.venv/bin/python scripts/check_room_observer.py \
  --bundle reports/my-room-observer --output reports/my-observer-assessment
```

The source run must be terminal with clean owned shutdown, intact frozen inputs
and its independently bound room audit. Current per-step agent exports require
one actual native result per delivered command; missing records are rejected
rather than reconstructed. Procedure authoring, live inference, hidden reasoning,
visual model success and useful rehearsal remain separate integrations.
