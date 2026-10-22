# Architected specimens in the furnished laboratory

Updated 22 October 2026. **Numerical and complete furnished-room qualification passed under the recorded source version.** All ten hackathon goals remain active.

## Published examples and our scope

[Zheng et al., Science 2014](https://dspace.mit.edu/entities/publication/b00ea3cf-5b5e-459b-b7b2-cde1e884536f) provides an experimental reference for architected lattice materials. [Ultrastiff metamaterials, Nature Communications 2024](https://www.nature.com/articles/s41467-024-47089-8) supplies the Schwarz-P level-set construction and a printed-lattice compression workflow, including repeated specimens and force/displacement analysis. These motivated the geometry and experiment interface before implementation.

Our BCC reference connects cell centers to corners. The Schwarz-P specimen thickens the level set `cos(X) + cos(Y) + cos(Z) = 0`. Both use two units per axis, explicit occupied volume cells, six conforming positive tetrahedra per cell and flat end caps. They are authored, voxel-resolved approximations. The material, density, loading rate, relative density and end caps do **not** reproduce either paper. No experimental predictive fidelity is claimed.

The immediate scientific quantity is **recoverable elastic strain energy per measured mass**. This is not toughness, fracture energy, crush performance or a materials discovery.

## Exact specimens and physics

Both envelopes are 35 × 30 × 40 mm. Their constituent model is synthetic stable Neo-Hookean elasticity, 50 kPa modulus, Poisson ratio 0.3 and density 500 kg/m³. The declared compression target is 8%; the current architecture domain is limited to 10%.

| Specimen | Spatial nodes | Tetrahedra | Occupied volume | Nominal mass |
|---|---:|---:|---:|---:|
| BCC strut reference | 10,179 | 34,560 | 41.67% | 8.7500 g |
| Schwarz-P reference | 10,372 | 32,640 | 39.35% | 8.2639 g |

Mass and the full inertia tensor are integrated from actual tetrahedral volumes. No source measurement is rescaled. Only platen motion is prescribed; specimen coordinates come from Newton. The process uses zero gravity, 96 VBD iterations, a 1/960 s timestep and a declared per-vertex contact penalty of 1,000 N/m. Self-contact is disabled. Rigid handling has gravity and uses a cuboid envelope collider, with the architecture mesh attached visually. Handling and the deformable process remain separate representations.

The [sensitivity audit](../reports/architected-spatial-qualification-001/qualification.json) passed **49 checks**: exact geometry/mass identity, independent 3D energy and force balance, 1/480 versus 1/960 s, doubled contact penalty, and a separate single-world reference. Force changed by at most about 0.070% across those comparisons; the independent-world difference was about 0.003%. This does not establish continuum mesh convergence or empirical calibration.

Baseline holding forces were about 0.466 N and 0.654 N; elastic energies were about 0.000780 J and 0.001093 J. Actuator work and stored energy differed by less than 0.3% in that numerical case. These are outputs of the authored models.

## Preserved failures

- Process attempts 001–003 failed force equilibrium and work/energy checks with the excessively stiff fine-mesh contact setting. Increasing iterations alone did not resolve them.
- Attempts 007 and 009 retained a failed high-penalty condition. Acceptance criteria were not loosened. The final lower-penalty regime was independently checked against timestep, penalty and sibling-world variations.
- The initial octet voxel geometry was non-manifold and is refused. Qualified octet meshing remains open.
- [Room attempt 001](../reports/native-room-spatial-architected-001/qualification.json) failed before scientific acquisition: SDK mass/inertia readbacks were zero or incomplete, followed by failed bilateral grasp. The worker had already exited when a stop was attempted; no signal was sent.
- Initialization now authors rigid-body visual children before physics initialization, retains property input tensors, synchronizes their Torch writes before Warp/PhysX setters, and verifies real mass/inertia readbacks before motion and again at episode start. Invalid readbacks abort early. [Software qualification 050](../reports/native-labs-software-050/qualification.json) passed all **386 tests** before the subsequent observer extension. [Qualification 051](../reports/native-labs-software-051/qualification.json) renewed all 386 on the final observer and readiness source.

## Run and inspect

[Room attempt 002](../reports/native-room-spatial-architected-002/qualification.json) completed: **45 independent checks passed**, two valid archived experiments, 106,328 shared physics steps and zero monitored robot/workstation contact. Mass/inertia readbacks, bilateral grasps, lifts, every handoff, fresh contact weighing, refused 30% strain, online 8% compression, six native images per world and final independent science were verified. Both owned workers exited cleanly. Its readiness snapshot was preserved before the next detailed-frame source revision. New device/controller versions still need their own physical qualification.

- [BCC exact-trace replay](http://127.0.0.1:8788/spatial.html?run=architected-spatial-process-011%2Fbatch%2Fjob-0)
- [Schwarz-P exact-trace replay](http://127.0.0.1:8788/spatial.html?run=architected-spatial-process-011%2Fbatch%2Fjob-1)
- [Completed furnished-room workflow](http://127.0.0.1:8788/?view=nativeLabs&native=reports%2Fnative-room-spatial-architected-002%2Fsession%2Fphysical)

The viewer verifies actual trace hashes and links the numerical matrix. A numerical fixture does not qualify robot delivery. Room camera captures, execution, monitored contacts and scientific validity are separate evidence.

```bash
vendor/IsaacLab/.venv/bin/python scripts/build_architected_room.py --output reports/my-architected-template
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/qualify_spatial_room.py \
  --room reports/my-architected-template --num-worlds 2 --stage workflow \
  --strain 0.08 --probe-limits --output reports/my-architected-room
```

New configurations still require qualification. Earlier uniform-coupon room and agent results remain preserved under their executed source versions. Strict current-source readiness gates can require requalification or versioned re-auditing after dependency changes; old passes are not automatically evidence for the new controller. Reusable models, useful Cosmos diagnosis, autonomous rehearsal, larger room variations, richer devices, biology extensions and complete Arena integration remain open.
