# Furnished rooms and spatial material physics

Updated 22 October 2026. These developments address the large environment/physics
stretch goals. They are not a claim that the full hackathon platform is finished.

## See the actual evidence

- [3D compression replay](http://127.0.0.1:8788/spatial.html?run=spatial-compression-qualification-002%2Fbaseline): orbit the specimen, select an exact solver snapshot, or play recorded loading/unloading. Four numerical cases are selectable. The browser verifies the trace SHA256 against its qualification and the numerical suite. This is an interactive replay, not a live physics control interface.
- [Two furnished native rooms](http://127.0.0.1:8788/?view=nativeLabs&native=reports%2Fnative-room-development-004%2Fsession%2Fphysical): latest real simulator frames, contact monitoring, public controller commands and eventual terminal outcomes. Select **Focus laboratory 0/1** for a full-width room camera. A progress file alone is not a liveness or success claim.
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
two independent rooms against that configuration. Its terminal report is
authoritative; launch is not qualification. Attempt 003 failed before physics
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

## Integration still required

1. Reachable robot handoff to the compression workstation, with custody, contact,
   fixture/interlock and misloading checks.
2. Trigger the spatial process from that qualified physical loading; preserve
   specimen identity, geometry, mass, material parameters and measurement lineage.
3. Display the solved deformed mesh at the actual instrument in the full-room
   observer. A rigid handling proxy and a separate deformable process model must
   be identified explicitly until shared deformable manipulation exists.
4. Qualify independent furnished-room variants and their instrument jobs together,
   followed by rehearsal/revision and scientific outcome evidence in those rooms.
5. Extend to architected specimens and appropriate source/experimental grounding.
   Fracture, plasticity and fluidics are still unimplemented. No empirical fidelity
   or general manipulation claim follows from the current numerical checks.

The [overall tracker](expansion-status.md) retains every other hackathon workstream.
These are substantial new environment/physics components, with a remaining
integration gap. Agent comparison runs must not displace that work.
