# Inspect the actual native laboratory in 3D

The [room observer](http://127.0.0.1:8788/room.html?bundle=native-room-observer-003) is a freely orbitable browser view exported from the frozen USD of the completed heterogeneous laboratories. It joins the room, recorded handling positions, compression frame, actual applied lattice snapshots and scientific evidence. It does not start a new simulation.

## Use

1. Start `python3 scripts/serve_research.py --port 8788 --operator` if the localhost observer is stopped.
2. Drag to orbit, right drag to pan and scroll to zoom. **Whole room**, **Compression frame** and **Inside material** move between scales.
3. Select a laboratory and **Handling trajectory** or **Compression snapshots**. Scrub or play discrete recorded samples. Walls and routes can be toggled.
4. Material vertices and crosshead positions are actual native applied-state snapshots. The accompanying Isaac image matches that snapshot; force, height and energy come from its original GPU process frame.
5. The camera-wall link returns to complete execution/custody/audit evidence. The export manifest records original input hashes.

Routes join discrete recorded centres without reconstructing intermediate motion. Earlier runs did not record each robot link rotation, so the observer omits articulated robot geometry and uses labelled base, tool and sample markers. Room geometry remains authored geometry except the explicitly replayed instrument state. A final valid episode is distinguished from the selected intermediate state.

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

The current export contains four completed rooms: compact/BCC, distributed/Schwarz-P, compact/Schwarz-P and distributed/BCC. Its 128-check correspondence assessment verifies input hashes, world/template identity, native affine transforms/primitive geometry, recorded position/episode identity, solver topology, six applied mesh/crosshead states per job and matching camera images. This qualifies observer correspondence, not new physical workflow success. Four software tests cover affine transforms/cylinder axes, invisible/unrecorded geometry, opacity and path/symlink escapes.

Browser rendering differs from Isaac: preview materials and triangle-fan tessellation are used; textures, subdivision and per-face materials are not a fidelity claim. Rigid handling and separate synthetic deformation remain distinct. Full robot-pose telemetry, live operation, additional functional instruments and broader scientific stretch goals remain open.

Software qualification 062 passed 410 tests on unchanged execution/viewer sources. Browser reviews at `reports/native-room-observer-ui-001` and `-002` verify orbiting, specimen/world switching, native image loading and correct own-job readouts.
