# Inspect the actual native laboratory in 3D

The newest completed [Arena replay](http://127.0.0.1:8788/room.html?bundle=native-room-arena-observer-001)
contains four furnished rooms, eight episodes, 1013 actual pose records per room
and seven completed compression jobs. The actual stock runner/native audit passed
412 checks: seven valid archives and one deliberate unscored control. Its current
recorded-view correspondence passed 229 checks. Select **Robot & recovery** for
full recorded handling, **Inside material** for original applied deformation and
native images, or switch rooms/layouts. Counts belong to the selected room and
separately state operational completion, valid/invalid science and unscored episodes.

The [last completed shared model-procedure replay](http://127.0.0.1:8788/room.html?bundle=native-room-procedure-replay-001)
preserves its two valid and two invalid conclusions. It shows the actual physical
trajectory and material states from procedure 003, using reference motion. The
separate [procedure/observation view](http://127.0.0.1:8788/room.html?bundle=native-room-live-010)
shows its recorded model choices and own-world requests/results; inference and
pose clocks are not invented or synchronized. Neither view is new physical
execution or a claim that rehearsal improved the conclusion.

The [room observer](http://127.0.0.1:8788/room.html?bundle=native-room-observer-003) is a freely orbitable browser view exported from the frozen USD of the completed heterogeneous laboratories. It joins the room, recorded handling positions, compression frame, actual applied lattice snapshots and scientific evidence. It does not start a new simulation.

For ongoing execution, use the separate [live native inspector](live-native-room.md)
and [open its current four furnished rooms](http://127.0.0.1:8788/room.html?bundle=native-room-live-006).
It displays actual sampled articulation poses through manipulation, commands,
epoch, observed mass lineage, owner identity and an independently timestamped
native camera. Its 76-check snapshot assessment does not qualify the workflow.
New recorded exports prefer this full progress channel when available and keep
equal-step reset boundaries distinct; legacy range-only records remain labelled.

The [completed full-progress replay](http://127.0.0.1:8788/room.html?bundle=native-room-observer-005)
comes from range workflow 009, whose independent workflow audit passed 118 checks
with two valid archives. Select **Robot & recovery** for 480 exact samples per
world through recorded manipulation and navigation, or **Inside material** for
the actual applied solver snapshots. Its separate correspondence assessment
passed 86 checks. Browser review at `native-room-observer-ui-007` verified the
rendered robot, 8.750 g diagnostic reading and the live distributed-room selection.

## Use

1. Start `python3 scripts/serve_research.py --port 8788 --operator` if the localhost observer is stopped.
2. Drag to orbit, right drag to pan and scroll to zoom. **Whole room**, **Compression frame** and **Inside material** move between scales.
3. Select a laboratory and **Handling trajectory** or **Compression snapshots**. Scrub or play discrete recorded samples. Walls and routes can be toggled.
4. Material vertices and crosshead positions are actual native applied-state snapshots. The accompanying Isaac image matches that snapshot; force, height and energy come from its original GPU process frame.
5. The camera-wall link returns to complete execution/custody/audit evidence. The export manifest records original input hashes.

Routes join discrete recorded centres without reconstructing intermediate motion.
The four-room bundle 003 did not record each robot link rotation, so it retains
labelled base, tool and sample markers. New version-2 range runs record actual
articulation poses. Where those exist, **Native robot poses (navigation)** and
**Robot & recovery** apply the original visual meshes in their measured link
frames, including actual wheel dimensions and carried sample poses. Other room
geometry remains authored except the explicitly replayed instrument state. A
final outcome is distinguished from the selected intermediate state.

The [articulated replay](http://127.0.0.1:8788/room.html?bundle=native-room-observer-004)
uses retained failed range attempt 003: world 0 has 163 exact samples and world 1
has 162. It is explicitly labelled **original workflow audit failed**, with zero
valid outcomes. Its separate correspondence qualification passed 44 checks;
that qualifies the visual/evidence mapping, not physical recovery or science.
Browser review verified world switching, play/pause, scrubbing and robot focus.
The four-room bundle's current-viewer correspondence rerun passed 132 checks.

## Build and qualify

Input must be a completed, cleanly stopped native spatial-room run with a passed independent room audit and unchanged frozen inputs. Use a fresh output:

```bash
vendor/IsaacLab/.venv/bin/python scripts/export_room_observer.py \
  --physical reports/native-room-spatial-variant-distributed-001/session/physical \
  --output reports/my-native-room-observer
vendor/IsaacLab/.venv/bin/python scripts/check_room_observer.py \
  --bundle reports/my-native-room-observer --output reports/my-observer-check
```

Open `/room.html?bundle=my-native-room-observer`. Native world bundles preserve their own geometry/network. Snapshots are extracted from native state files rather than guessed deformation. Browser assets, original audit bytes and each displayed Isaac image are hash checked.

To inspect a retained unsuccessful terminal attempt, explicitly add
`--include-unsuccessful`. Default export continues to refuse failed audits. This
mode requires completed native episode records, clean SDK/session shutdown and
unchanged bound inputs/auditor snapshots. It carries the original failed audit
status into the page and never infers workflow qualification. Missing instrument
jobs or link poses leave their corresponding controls disabled.

The current export contains four completed rooms: compact/BCC, distributed/Schwarz-P, compact/Schwarz-P and distributed/BCC. Its 128-check correspondence assessment verifies input hashes, world/template identity, native affine transforms/primitive geometry, recorded position/episode identity, solver topology, six applied mesh/crosshead states per job and matching camera images. This qualifies observer correspondence, not new physical workflow success. Four software tests cover affine transforms/cylinder axes, invisible/unrecorded geometry, opacity and path/symlink escapes.

Browser rendering differs from Isaac: preview materials and triangle-fan
tessellation are used; textures, subdivision and per-face materials are not a
fidelity claim. Actual articulation samples occur at range queries, mainly during
navigation in the older bundle; unrecorded pickup/placement is not reconstructed.
New full-progress telemetry and read-only live inspection are implemented as
described above. A completed furnished-room export using that new full channel,
interactive device control, additional functional instruments and broader
scientific stretch goals remain open.

Software qualification 062 passed 410 tests on unchanged execution/viewer sources. Browser reviews at `reports/native-room-observer-ui-001` and `-002` verify orbiting, specimen/world switching, native image loading and correct own-job readouts.
