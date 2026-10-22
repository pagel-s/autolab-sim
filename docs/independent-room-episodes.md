# Independent scientific episodes in furnished laboratories

This development connects the existing native per-world session/reset mechanism
to the heterogeneous furnished-room workflow. It is an engineering qualification
with public-sensor reference controllers. Model autonomy, learned motion and
rehearsal benefit are separate goals.

The physical qualification completed with **395 passed checks**, **seven valid
archived experiments and one deliberate unscored budget-control episode** across
**192,208 shared physics steps**. Four own-world resets preserved active sibling
state; monitored workstation-contact peaks were zero in every room. Both owned
workers exited cleanly. These are reference controllers, not model success.
The earlier four-room pass contains one episode per room and cannot establish
this reset capability. Launch identity is retained at
`reports/development-owned-qualification-008/launch.json`.

## Run

Use the prepared CPU/USD runtime from the repository root. The owner acquires the
shared GPU lease; do not start another simulator outside that lease.

```bash
vendor/IsaacLab/.venv/bin/python scripts/qualify_room_episodes.py \
  --bundle reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/worlds.json \
  --profile reset --episodes-per-world 2 --command-budget 12 --cameras \
  --output reports/native-room-episodes-001
```

The four compact/distributed BCC/Schwarz-P assignments are frozen again by the
new owning session. Native scene/body readbacks and each actual instrument job
are assessed anew. The historical pass is not rebound to the current code.

World 0 deliberately spends its first command budget on premature acceptance.
The instrument must refuse it, preserve an unscored terminal outcome and allow
that room to reset while another room remains active. Every other episode
attempts weighing, public support diagnosis, any required intervention/reweighing,
physical compression loading, the actual GPU assay and archive transfer.

The acceptance target of **seven valid complete episodes and one deliberately
unscored budget control** is now met, with four own-world physical resets and
unchanged sibling state at each reset instant. The independent audit is
`reports/native-room-episodes-001/room-episode-audit.json`; its status is
`qualified_with_truncations`, retaining the intentionally unscored episode.

## Inspect and assess

Open the native wall with
`http://127.0.0.1:8788/?view=nativeLabs&native=reports%2Fnative-room-episodes-001%2Fsession%2Fphysical`.
Cards retain each epoch's operational outcome, scientific score and command cost.
The catalogue binds the separate `room-episode-audit.json` and its frozen auditor
sources; a valid epoch does not overwrite the deliberate failure.

After `scene.json` and native articulation progress exist, export a fresh live
bundle using [the live inspector guide](live-native-room.md). Inspection remains
read-only. Native process identity is independent of the progress files.
The existing live export 006 now shows this completed reference run; it no longer
has live physical workers. Independent local-model validation has started in the
separate `native-room-model-episodes-001` session.

The independent assessment reuses the room experiment auditor for custody,
contact loading, mesh/material correspondence, actual camera/display states,
measurement freshness and scientific scoring. It adds exact world/epoch sets,
closed-journal equality, owned shutdown, independent controller results,
post-physics terminal/reset poses, own-layout reset positions and sibling
preservation. Frozen scenes, raw journals, trajectories and failed outcomes remain
the evidence. No body pose is repaired during transport.

Software mutation checks use actual support/reset fixture records to reject wrong
ports, stale epochs, missing boundaries, duplicated episodes and sibling-state
changes. They also reject the successful single-epoch furnished run as evidence
for a multi-epoch reset claim. These checks do not qualify furnished-room physics.
