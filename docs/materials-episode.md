# Materials manipulation and recorded-measurement baseline

The original runner has been replaced by the [agent environment](agent-environment.md). `run_materials.sh` remains a compatibility command; new reports are under `reports/agent-environment/`. Results described below in `reports/materials-episode/` are the historical pre-interface acceptance checks.

This episode connects a real Isaac contact simulation to the workflow contract and an author-published compression dataset. The robot is a scripted, privileged-state baseline. It does not establish LLM performance, learned manipulation, or physical material deformation.

## Scientific scope

The source is the BEAR crossed-barrel study, DOI [10.1126/sciadv.aaz1708](https://doi.org/10.1126/sciadv.aaz1708). The authors link their Crossed Barrel Dataset from [their data page](https://www.kablab.org/data). Our scope starts with a prepared specimen: identify, weigh, load, obtain a recorded compression measurement, and archive. Fabrication and experiment selection are outside this episode.

`scripts/recorded_materials.py` reads exact archive members, verifies source column units, converts g to kg, mm to m, and kN to N, and hashes the parameter table and selected curve. The selected record is campaign 1, n=8, theta=75°, r=2 mm, t=0.7 mm. Its recorded mass is 2.496 g; author-reported toughness is 5.749459945 J. Toughness is taken from the authors' table, not recomputed by integrating a raw machine-coordinate curve with an unverified contact origin.

The orange rigid specimen is a **handling proxy**, not a reconstruction of the source's hollow-strut geometry. Its physical mass is configured from the bound record before reset. A stable balance contact yields a separate, uncalibrated simulated weighing estimate. Compression is discrete-event recorded-data replay: the clock advances by the recorded acquisition duration, with the crosshead held clear. The rigid body is not crushed, and no PhysX force is presented as material strength.

## Run

The Isaac environment must already be installed. Place the authors' archive at `.cache/datasets/CrossedBarrel.zip`. It is excluded from Git; source redistribution licensing has not been established. Download from the authors' linked Crossed Barrel folder using its download option. The selected member hashes are recorded in `reports/materials-episode/source-record.json`.

```sh
./scripts/run_materials.sh nominal 11
./scripts/run_materials.sh misaligned_load 23
./scripts/run_materials.sh identity_uncertain 37
```

The wrapper checks the report status, because application shutdown can mask a Python exception in Isaac's process exit status. Reports and milestone renders go into `reports/materials-episode/<fault>-<seed>/`. Seeds perturb the initial specimen's XY position by up to 1 mm before physics initialization; they do not randomize the whole laboratory.

## What physical success requires

- IK succeeds and the settled TCP tracking error is below 8 mm at each waypoint.
- Both fingers report contact before a grasp is accepted.
- The initial grasp physically lifts the specimen by more than 100 mm.
- Each station placement is within 2 mm of its named USD load frame.
- During a 120-step observation window, positional drift remains below 0.2 mm and the intended support reports positive vertical contact force.
- The gripper TCP is at least 120 mm from the released specimen.
- Workflow dependencies, identity, occupancy, and sample/result association pass before custody or completion is committed.

The TCP clearance check is a limited loading gate, not a whole-robot safety certification. The current `guard_clear` gate uses that same clearance proxy; there is no modelled enclosure or independent guard sensor. Physical contact and a tracking check do not prove a collision-free swept volume. Equipment is an engineering prototype with estimated friction and mass; no calibration against a real installation has been performed.

The balance is explicitly configured **without its removable draft shield** to permit robot loading. It is an open-pan handling prototype; analytical resolution and environmental effects are not modelled. The compression crosshead is raised for wrist clearance. Paths withdraw vertically before traversing, avoiding a finger sweeping through the released specimen.

## Failure cases

`misaligned_load` physically releases the specimen 12 mm off centre. The placement gate must reject it without changing custody. The baseline then performs one contact-based regrasp and recentres it. Failure on that bounded retry ends the episode.

`identity_uncertain` supplies an unreadable structured identity observation. The workflow invalidates verification and safely stops before pickup. This exercises orchestration; it is not an OCR/barcode benchmark.

The nominal controller reads true poses for IK and placement correction. A future LLM interface must expose permitted observations and action requests, with evidence generated inside a trusted simulator adapter. It must never let an agent submit its own `settled`, `robot_clear`, or provenance flags. Current Python contract objects are internal APIs, not a security boundary.

## Remaining benchmark work

General robot motion planning, collision monitoring, realistic instrument interfaces, biological contact transfers, a validated biology outcome provider, broader randomized layouts, and LLM/RL evaluation remain to be implemented. The rigid handling proxy must also be replaced or calibrated before making claims about geometry-dependent grasp generalization. The recorded dataset enables reproducible outcomes; it does not validate autonomous scientific discovery.

## Validation on 2026-10-18

Three final-version checks passed on the local RTX 4080: nominal seed 101 completed; seed 23 rejected a 12.923 mm balance offset, physically recovered to 1.097 mm and completed; seed 37 safely stopped on uncertain identity before any Cartesian move. The nominal balance/tester/archive errors were 1.100 / 0.541 / 0.779 mm. Eight software tests and all ten USD-file validations passed. These are small deterministic acceptance checks, not success-rate estimates. See `reports/materials-episode/validation-summary.json` and the per-episode traces.
