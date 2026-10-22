# Furnished rooms and spatial material physics

Updated 22 October 2026. These developments address the large environment/physics
stretch goals. They are not a claim that the full hackathon platform is finished.

## See the actual evidence

- [3D compression replay](http://127.0.0.1:8788/spatial.html?run=spatial-compression-qualification-002%2Fbaseline): orbit the specimen, select an exact solver snapshot, or play recorded loading/unloading. Four numerical cases are selectable. The browser verifies the trace SHA256 against its qualification and the numerical suite. This is an interactive replay, not a live physics control interface.
- [Two furnished native rooms](http://127.0.0.1:8788/?view=nativeLabs&native=reports%2Fnative-room-development-004%2Fsession%2Fphysical): latest real simulator frames, contact monitoring, public controller commands and eventual terminal outcomes. Select **Focus laboratory 0/1** for a full-width room camera. A progress file alone is not a liveness or success claim.
- [Actual first room process](http://127.0.0.1:8788/spatial.html?run=native-room-spatial-fixture-001%2Fsession%2Fphysical%2Fspatial-batches%2Fbatch-000%2Fjob-0): orbit the actual online-solved coupon. Its process batch completed, but the room attempt failed during camera capture; the viewer explicitly retains that distinction. The same page supports subsequent complete room jobs and links back to their execution evidence.
- [Room geometry checks](../reports/native-room-geometry-004/qualification.json): seven static checks passed, including the entire support-withdrawal swept volume. This is separate from dynamic qualification.

Start the human observer, if it is not already running:

```bash
python3 scripts/serve_research.py --port 8788 --operator
```

## Furnished room execution

`build_native_room.py` produces a flattened USD room and a station network. Each
10 × 7 m room contains eight furnished workstations, wall cabinets, a real mobile
articulation and a bench-height arm mount. Nine collision groups cover all eight
stations and the room shell, with 216 colliders. Independent worlds are spaced
12 m apart. This is reference-inspired simplified geometry, not the detailed
browser-gallery instruments or a calibrated hardware twin.

The first connected route is **prepared specimen → balance → archive**. Actual
wheel motion, grasping, force measurement, support withdrawal, reweighing,
reference numerical assay and scientific scoring run in the native room. Five
other workstation process jobs remain unconnected: compression, two printing
slots, supplies and quarantine. Their furniture/device collision geometry exists;
that does not mean their scientific process is implemented.

`native-room-development-001` physically picked, transported and weighed the
specimen at 8.000 g after support withdrawal. It then failed its unchanged 4 mm
TCP tolerance when retreating to the carrying pose (4.05 mm error), before
archive. Development 002 then exhausted its physical docking correction budget:
rotation of the taller carrying configuration produced lateral drift that the
old 0.15 m staging approach did not correct. Both failed runs are preserved.
Template 006 retains the 0.95 m carrying pose and separate loadcell pedestal,
adds 0.30 m dock staging clearance, corrects inherited display extent hints and
authors load-port positions consistent with the runtime. Development 004 runs
two independent rooms against that configuration. It **completed successfully**:
two valid archived experiments, **45 independent audit checks**, 59,688 shared
physics steps and zero monitored workstation-contact peaks. The owned SDK worker
and coordinator exited. Its [independent audit](../reports/native-room-development-004/session-audit.json)
is authoritative. Attempt 003 failed before physics
because a USD build had failed; no physical result is attributed to that attempt.

```bash
vendor/IsaacLab/.venv/bin/python scripts/build_native_room.py \
  --output reports/native-room-my-template
vendor/IsaacLab/.venv/bin/python scripts/check_native_room_geometry.py \
  --room reports/native-room-my-template --output reports/native-room-my-geometry
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/qualify_native_room.py \
  --room reports/native-room-my-template --num-worlds 2 \
  --output reports/native-room-my-run
```

The configured simulator EULA has already been accepted on this workstation.
The session freezes its scene inputs and holds the shared GPU lease. Every fresh
layout still needs physical qualification. Reference state/IK control is explicit;
there is no learned robot-control or perception-docking claim.

## Actual spatial deformation

The first development run uses pinned **Newton 1.5.2 / Warp 1.16.0**, on CUDA.
Its 40 mm cube has **216 free spatial nodes, 625 tetrahedra and 300 actual boundary
triangles**. Its material is a synthetic stable Neo-Hookean elastic solid:
50 kPa Young modulus, Poisson ratio 0.3 and density 250 kg/m³. Nodal mass is lumped
from actual tetrahedron volumes (16 g total). Gravity is zero for this isolated
constitutive/contact fixture.

Only the upper rigid platen is prescribed. Both platens generate real rigid–soft
contacts; specimen nodes evolve through VBD. No specimen vertex is animated or
kinematically scaled. Contact reactions use the pinned solver's force-harvesting
kernel; source hashes are recorded. An independent NumPy implementation checks
the same energy/stress law, including finite-difference energy derivatives,
small-strain limits, rigid invariance and reporting inverted elements.

[Development 001](../reports/spatial-compression-development-001/qualification.json)
passed eight basic checks. At a hold snapshot, height was 29.85 mm, lateral widths
43.04 mm, upper reaction 24.77 N and elastic energy 0.1173 J. It unloaded to
approximately zero strain energy. These values describe this authored synthetic
model, not a measured polymer or a discovered material.

[Spatial qualification suite 002](../reports/spatial-compression-qualification-002/qualification.json)
passed **23 checks across four fresh GPU cases**: baseline, halved time step,
doubled modulus and refined mesh. The refined specimen has 729 nodes and 2,560
tetrahedra. Checks cover trace/source binding, independent force equilibrium,
recomputed 3D energy, loading work and numerical sensitivity. Holding force changed
by 0.0064% with halved time step and 0.0382% with mesh refinement. Doubling modulus
produced 1.99958 times the force. Work exceeded stored elastic energy by 2.0% in
the baseline and 10.3% with the refined mesh; exact energy conservation or a
validated dissipated-energy prediction is not claimed.

Suite 001 is preserved as **failed**. Its work estimate used sparse observer
snapshots, aliasing the initial contact-force transient. The solver now measures
contact work at every integration substep on GPU, using a kernel checked against
an analytic discrete-work fixture. Sparse estimates remain in suite 002 alongside
the actual measurements (baseline 0.1437 J sparse estimate versus 0.1197 J measured
work and 0.1173 J stored elastic energy). The physics snapshots were not repaired
to make the audit pass; the work measurement acquisition was corrected and all
four physics cases rerun.

```bash
vendor/IsaacLab-Arena/.venv/bin/python scripts/qualify_spatial_compression.py \
  --output reports/spatial-compression-my-run
vendor/IsaacLab/.venv/bin/python scripts/qualify_spatial_suite.py \
  --output reports/spatial-compression-my-suite
```

Both launchers use the shared GPU lease. Compilation/startup cost is additional
to the timed solver loop. The viewport is a lightweight observer of the saved
tetrahedral surface, independent of the simulator camera. It makes the numerical
result inspectable; it is not a photorealistic instrument render.

## Online instrument integration development

`labenv/spatial_process.py` is the reusable process provider. Each job carries an
explicit specimen identity, actual proxy dimensions/mass, authored material,
requested compression strain and mesh resolution. A dispatch builds independent
Newton worlds and solves them in one GPU batch, inside the existing Isaac process.
The [native provider qualification](../reports/spatial-native-provider-001/qualification.json)
passed **19 checks**. Two 35 × 30 × 40 mm, 8 g coupons produced about 16.25 N and
32.51 N under doubled stiffness. The first response matched a separate single-world
solve, while an actual PhysX body continued correctly after the numerical jobs.
This qualifies the provider and context coexistence, not robot delivery. The
Newton process fixture has zero gravity, while native robot handling runs with
gravity. Its process does not simulate gravitational sag or soft-body grasping.

The new `build_spatial_room.py` creates a 12 × 10 m room with separate preparation,
balance, guarded compression and archive ports. A continuous circulation aisle
serves them; return-to-balance routes are explicit. The new room action profile
adds `move_sample(destination)` and `spatial_compression(strain)`. It does not insert
a diagnostic procedure or silently convert a requested force into a strain.

The native bridge verifies compression-port deposit, contact load, released
gripper and robot clearance before closing the physical guard. It submits the
actual specimen parameters, applies online-solved mesh snapshots and the platen
trajectory inside the room, captures actual native instrument views, retracts and
reopens before publishing the measurement. The rigid handling proxy remains a
distinct representation, with its crosshead collision pair filtered while Newton
owns process contacts. Robot/guard/furniture contacts remain monitored. This is
not shared-engine deformable grasping or a validated hardware interlock.

The first [physical spatial fixture](../reports/native-room-spatial-fixture-001/qualification.json)
**failed** during native camera evidence capture because `hashlib` had not been
imported. It had already refused the wrong port, physically corrected the biased
mass to 8 g, transferred and released the specimen within 86 µm of the compression
port, verified pad support and the closed guard, invoked the solver and applied
its first mesh in the actual instrument. The first native PNG and all failure
evidence remain preserved. This is partial execution, not a successful fixture.

The missing import is repaired. A USD inheritance isolation test also protects
each world's mesh/proxy visibility from sibling changes. Software qualification
042 passed all 373 tests. After operator lifecycle checks and the new observer
controls, qualification 047 passed all 377 tests, including rejection of fixture-only
proof or incomplete manifests at the full-workflow preflight path. The new
[complete two-world workflow](../reports/native-room-spatial-workflow-001/qualification.json)
started at 06:23 UTC on 22 October and **completed by 06:59 UTC**. Both independent
12 × 10 m rooms archived with valid conclusions, after 106,272 shared physics
steps. All **37 independent integration checks passed**, including three actual
grasp/lift/deposit chains per world, verified guard motion, online spatial jobs,
six source/state-bound native instrument images per world, independently
recomputed 3D energy and scientific scoring. Robot/workstation contact peaks
were zero within the declared 15-group/19-body monitor. Both owned processes
exited cleanly. The [audit](../reports/native-room-spatial-workflow-001/spatial-room-audit.json)
and frozen source/input files are authoritative.

The two job outputs were about 16.25 N holding reaction and 0.077 J elastic
energy. Initial readings of 2.951/2.952 g became 8.000 g after physical support
withdrawal. A two-world Newton batch used actual loaded specimen dimensions/mass;
its separate solver-owned mesh was applied at each instrument. The current
operator preflight and readiness gate accept this exact complete workflow;
browser launch/restart/stop qualification of the new preset remains separate.

```bash
vendor/IsaacLab/.venv/bin/python scripts/build_spatial_room.py \
  --output reports/native-spatial-room-my-template
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/qualify_spatial_room.py \
  --room reports/native-spatial-room-my-template --stage balance --num-worlds 1 \
  --output reports/native-room-spatial-my-fixture
# After fixture qualification, run the complete route in independent rooms:
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/qualify_spatial_room.py \
  --room reports/native-spatial-room-my-template --stage workflow --num-worlds 2 \
  --output reports/native-room-spatial-my-workflow
```

The observer's **Environment & physics evidence** shortcuts expose these distinct
artifacts. Once a room has process camera records, its camera selector can show
the exact captured compression stages at full size. A published spatial assay
also exposes **Orbit this actual instrument job in 3D**. These are human observers,
not hidden evaluator channels for agents. A deliberate wrong-hash browser fixture
was refused, preserving the original physics artifacts unchanged.

## Remaining integration and development

The bounded loading → guard → spatial process → native mesh/view → retrieval →
archive chain is now physically executed and independently audited. Remaining work:

1. Qualify independent room variations, specimen geometry/material variations and
   additional functional instrument jobs. Arbitrary layouts remain unsupported.
2. Connect useful agent-selected diagnosis/rehearsal and model-driven scientific
   decisions to these furnished spatial rooms. Current controllers are public
   reference procedures, with privileged state/IK manipulation skills.
3. Add richer instrument geometry and behavior, plus architected specimens with
   appropriate literature/source and experimental grounding.
4. Extend beyond the bounded synthetic elastic model. Fracture, plasticity,
   fluidics, fully coupled soft-body manipulation and empirical calibration remain
   unimplemented or unvalidated; no such claim follows from the present checks.
5. Qualify the new browser preset's physical lifecycle, scale complete room
   variants and integrate the complete mobile task into the Arena runner.

The [overall tracker](expansion-status.md) retains all ten hackathon workstreams.
The new room integration closes one important gap, not the complete project.
