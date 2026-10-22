# Inspect the actual material assay inside a furnished room

Updated 23 October 2026. This human observer connects native room geometry to
recorded scientific instrument states. It never issues robot or device commands.

## Open and use

Open the [completed model-procedure rooms](http://127.0.0.1:8788/room.html?bundle=native-room-live-010),
choose a **Laboratory**, then select **Inside material**. The six discrete states
show the original applied mesh and crosshead position, platen reaction, specimen
height and elastic strain energy. Scrub **Snapshot** or select **Play recorded
snapshots**. The camera below the evidence panel belongs to the same captured
native step. The model's unchanged procedure and native command results remain
visible alongside it, including the refused weighing operation.

**Robot & recovery** or **Whole room** returns to the latest native robot/sample
pose channel. The recorded assay mesh is removed and its readouts hidden. World
selection clears the previous instrument state; an instrument job must belong
to the selected world and episode. A delayed response cannot replace a newer
selected world/job, and delayed live camera decoding cannot overwrite recorded
instrument inspection.

The [current upstream Arena rooms](http://127.0.0.1:8788/room.html?bundle=native-room-live-011)
use the same interface. **Inside material** becomes available only when the
selected world/episode has a complete native capture set. The current process
check and pose age describe that separate running execution. They do not make
the completed model procedure live, or establish Arena qualification.

## Exactly what is rendered

`/api/room-instrument` reads six original captures at provider frames
`0, 21, 27, 32, 48, 60`. It checks each captured mesh against the actual solver
nodes translated into the frozen instrument coordinate system, and the native
crosshead against its authored body origin and actual solver platen position.
The body origin is offset from the sample port; using the latter gives an
incorrect actuator position and is rejected.

The interface uses the original surface topology, actual readback vertices,
force/height/energy and PNG bytes. Mesh, camera, actuator, world, episode, job,
provider time and native step are bound. It does not interpolate mesh states.
Robot articulation is hidden during recorded instrument inspection because those
six captures do not contain matching link poses. Other room geometry stays
authored. Physics continues independently when its worker is live.

The provider is synthetic **3D Neo-Hookean elastic deformation/contact** on BCC
or Schwarz-P architectures. Handling uses a separate rigid proxy. This does not
qualify calibrated material behavior, self-contact, plasticity, fracture or
fluidics. An acquired assay can still belong to a scientifically invalid workflow.
Refused acquisitions retain their recorded states and refusal labels; incomplete
capture sets are not advertised as ready.

## Evidence and reproduction

The actual unchanged 14B procedure completed four rooms at
`reports/native-room-probe-transfer-003`: **two valid and two invalid conclusions**,
all four archived, over **144,984 shared physics steps**. Independent review
`room-probe-transfer-review-002` passed 369 authorship, 261 physical and 13
cross-stage checks. This shared developmental plan omitted support withdrawal;
it does not demonstrate rehearsal benefit or successful scientific protection.

Recorded instrument assessment **003 passed 117 correspondence checks across
all four rooms**. The independent checker reads original native evidence and
compares all six mesh/actuator states, timestamps, solver measurements and PNGs
with the API response. Eight boundary tests exercise retained actual captures;
four additional readiness tests reject changed/missing sources or inputs,
incomplete worlds and promoted scope. Full software qualification **126 passed
605 tests**, with no failures/errors/skips and unchanged sources.

Browser review inspected both BCC and Schwarz-P compressed states, their exact
readouts, six-frame playback, world switching and return to native robot poses.
Navigation to the new Arena tab initially timed out; the same tab subsequently
loaded and showed verified owners/fresh native records. No loading-speed or
rendering-performance improvement is claimed.

```bash
taskset -c 16-31 vendor/IsaacLab/.venv/bin/python \
  scripts/check_room_instrument_observer.py \
  --bundle native-room-live-010 --output reports/my-instrument-check
taskset -c 16-31 vendor/IsaacLab/.venv/bin/python \
  scripts/qualify_live_room.py \
  --bundle native-room-live-011 --output reports/my-live-check
```

Use fresh output directories. Recorded-instrument correspondence and live-owner
correspondence are separate readiness gates. The latter requires actual workers
at assessment time; replay of a stopped run cannot close it. Historical model
episodes remain failed/unscored when inspected through the shared viewer.
