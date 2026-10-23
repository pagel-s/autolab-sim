# Share and inspect the laboratory without Isaac or a GPU

The portable package contains interactive recorded laboratories, their actual
robot poses, programs and journals, native material snapshots, matching camera
images and original evidence files. A collaborator needs **Python 3.10+ and a
browser with WebGL**. No Python packages, model checkpoint, USD installation,
Isaac runtime, GPU or original-machine service is needed.

The current local package is `outputs/portable-replay-004`. Its separately owned
stdlib-only service is at **http://127.0.0.1:8802/**. It was actually launched with
`/usr/bin/python3 -S`, disabling third-party site packages. The reference record
contains four scientifically valid conclusions; the separate actual-model record
contains two valid and two invalid conclusions. **These are separate cases, not
a controlled estimate of model improvement or rehearsal benefit.**

## Transfer to a collaborator

Send `outputs/portable-replay-delivery-003/autolab-replay.zip` and the small
`reports/portable-replay-delivery-003/qualification.json` checksum receipt.
Extract the archive, enter its `autolab-replay` directory and run:

```bash
python3 -S serve.py --bundle . --port 8802 \
  --expected-manifest-sha256 f251bb018917557d39a448fb6e93ab181205d286623ac768821ac79238a21173
```

Open http://127.0.0.1:8802/. Select an execution and laboratory, orbit the
furnished room, scrub the exact recorded robot samples, select program nodes and
journal events, then choose **Inside material** to inspect the six native mesh,
actuator, force, height, energy and image snapshots from an actual instrument job.
The browser's playback clock is not a new physical simulation. It displays
discrete recorded samples without interpolating robot motion or material states.

The **scientific-consequences panel** shows every world's final archived outcome,
accepted balance mass, actual recorded PhysX body mass, and elastic energy per
mass under both denominators. Selecting a laboratory highlights its source-bound
detail and evidence links. This arithmetic panel is explicitly **evaluator-only**:
the body mass was unavailable to the scientific agent. Its illustrative pair and
all six pairwise comparisons are post-hoc explanations, not a new measurement,
preregistered material ranking or established benefit from rehearsal. Scrubbing
the robot or journal does not change these clearly labelled final outcomes.

The page prominently says **recorded-only**. Live ownership, native-worker and
model-service verification remain false. The package preserves the recorded
scientific outcomes and declares synthetic material-model limits; it does not
establish empirical fidelity, a learned robot policy or an improved agent.

## Verification

The export has 185 unique content-addressed files, 142 original JSON/JSONL/PNG
aliases and 94 exact API/static routes. Original source evidence is copied byte-for-byte
and never rewritten. Shared files are deduplicated by SHA-256.

`reports/portable-replay-assessment-003/qualification.json` records **299 passed
checks** against the actual running portable server. These include every HTTP
route and alias, equality to the source scene/robot/trajectory/material/state
views for all eight laboratories, actual system-Python process identity, absence
of simulator/GPU libraries, recorded scientific outcomes, read-only methods,
traversal rejection, requested-digest checks and final bundle immutability. Both
scientific-consequences payloads are independently reconstructed from the actual
original audits, instrument traces and PhysX readbacks. Five focused Python tests
exercise startup and post-start byte tampering, path escapes, symlinks, false
live-status leakage, and changed scientific-projection inputs or agent boundaries.

Browser review found and fixed a cross-world instrument selector bug in the
earlier package. The old service was retired after exact host identity
verification, and its evidence remains preserved. The fresh package chooses a
job belonging to the newly selected world and retains a valid manual selection
when refreshing that same world. An execution test of the actual exported
JavaScript reproduces the earlier failure and passes all four repaired selection
checks: `reports/portable-replay-selection-regression-001/qualification.json`.
The current export also passes that selector test and six asynchronous
scientific-panel checks, including stale-response rejection and per-world
selection: `reports/portable-replay-selection-regression-002/qualification.json`.
The former003 service was deliberately retired after exact supervisor/child
identity verification; its closure is in `reports/portable-replay-retirement-002`.

The server checks all files before starting and rechecks served bytes on every
request. An external manifest pin is supported. Checksums detect byte changes;
they are not an independently authenticated signature. Keep the separately
provided report or compare its hash through your trusted collaboration channel.

## Build another package

The creator uses the existing CPU/USD environment only to export the geometry.
The resulting package runs independently.

```bash
vendor/IsaacLab/.venv/bin/python scripts/export_portable_replay.py \
  --output outputs/portable-replay-FRESH \
  --report reports/portable-replay-export-FRESH \
  --scientific-report reports/scientific-consequence-003/projection.json
```

Use a fresh destination for each export. Only completed, independently bound
physical evidence is accepted. Large generated bundles and transfer archives
stay under ignored `outputs/portable-replay-*` directories; the code, small
manifests, qualification and ownership receipts can be versioned separately.
