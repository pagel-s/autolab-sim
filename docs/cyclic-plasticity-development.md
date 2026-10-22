# Cyclic material physics — experimental, not qualified

The new [coordinate/isolation diagnosis](mpm-coordinate-isolation.md) freezes
single-world, original translated, coincident-coordinate and neighbor-material
controls before GPU execution. It is queued after exact physical-procedure owner
028, under owned supervisor 029. No new solver result or qualification is claimed.
Software qualification 121 passed 585 tests. The default coordinate layout and
original numerical acceptance limits remain unchanged.

Matrix 004 exited 139 during refinement. The original stale `running` record is
preserved; the exact owner is absent and `mpm-matrix-crash-review-001` records the
observed terminal tool result. The independent partial audit passed 130/133 checks
and rejected the incomplete matrix and duplicate-world response in both completed
cases. No segmentation-fault cause is established.

`mpm-refinement-diagnostic-001` then ran the **same fine inputs, production code,
solver settings and SDK** alone in an owned worker. All three worlds completed
960 steps; actual exit 0 and captured stderr are durable. Independent review
recomputed cycle measurements, but elastic world-0/world-2 peak forces differed
by **51.1%**, against the unchanged 2% limit. Completion did not qualify numerical
accuracy or identify the earlier crash cause. Native coupling remains open.

Next numerical work must explain duplicate-world response and timestep/resolution
sensitivity while retaining the original controls. The diagnostic launcher is
`scripts/probe_mpm_refinement.py`; it does not replace the full matrix.

The controlled probe `mpm-contact-basis-paired-002` completed after exact
local-model revision owner 019 exited. Interrupted predecessor 001 is preserved;
it produced no solver results. The fresh run compared an S2 control and particle-based `pic8`
contact with the same captured production/SDK implementation, original materials,
packing, 1/240 s timestep, 1000-iteration budget and 4 s loading/unloading cycle.
Only collider interpolation changes. The launcher records every solver report,
independently recomputes cycle work/height and measures actual centre/parcel
intrusion at the end of loading. This diagnostic does not replace the original
recovery, timestep/resolution and duplicate-world matrix. No numerical result,
new acceptance definition or native instrument integration is claimed from this
comparison. Each case captured 960 solves; S2/pic8 reached the unchanged
1000-iteration budget 822/759 times. Read-only review
`mpm-contact-basis-review-001` independently recomputed work, height and actual
parcels from hashed solver records and passed **64 evidence checks**.

| Elastic-control observation | S2 | Particle contact (`pic8`) |
| --- | ---: | ---: |
| Signed residual height strain | −0.023889 | −0.007486 |
| Peak particle-centre intrusion at end of loading | 1.449 mm | 0.219 mm |
| Peak parcel-extent intrusion at end of loading | 3.416 mm | 1.555 mm |
| Loading platen work | 0.029561 J | 0.016573 J |

These diagnostic improvements do not establish convergence. Full matrix
`mpm-cyclic-matrix-004` ran under exact owner 022 after model-plan
physical transfer owner 021 exited, then crashed as recorded above. It used the original
elastic recovery, plastic contrast, independent duplicate world, timestep and
resolution limits, with PIC/pic8/1000 iterations. Native coupling and empirical
validity remain open even if that matrix eventually passes.

```bash
vendor/IsaacLab-Arena/.venv/bin/python scripts/probe_mpm_contact_basis.py \
  --after-owner-record reports/development-owned-qualification-019/launch.json \
  --output reports/my-contact-basis-diagnostic
```

The 5000-iteration PIC/S2 diagnostic completed at
`reports/mpm-solver-diagnostics-iterations-5000-001`. It captured all 960 reports;
800 reached the iteration budget. Largest reported L2/Linf decreased to
0.0001463 / 0.002163, but elastic residual height strain worsened to −0.05425
from −0.02389. Plastic residual strain was 0.15299. This does not restore the
predeclared elastic control or qualify plasticity.

The read-only `reports/mpm-solver-iteration-review-001` passed 68 evidence checks,
recomputed work/height and verified unchanged materials, timestep, tolerance,
particle masses and installed solver sources. Production bytes differ by the
optional iteration parameter and its validation; that difference is explicitly
bound rather than described as an identical-source paired experiment. The sole
changed recorded solver setting is the iteration budget. Lower residuals did
not establish numerical accuracy. Contact/grid and parcel-extent diagnosis
remain necessary before another sensitivity matrix; no limits were relaxed.

Updated 22 October 2026. The new standalone MPM process is **development work**.
It is not a calibrated material model or a connected native laboratory device.
No plasticity, energy-absorption advantage or successful numerical qualification
is claimed from the current probes.

The read-only diagnosis at `reports/mpm-failure-diagnosis-001` now binds actual
particle/parcel, platen, force and kinetic-energy records from matrix 003. Final
elastic height drift and kinetic energy are small relative to the remaining
height error, so longer settling alone is a weak next hypothesis. Actual material
points/parcels also extend above the prescribed platen at peak loading. These are
diagnostic observations; contact/grid convergence and the extent measurement
require investigation before a new matrix. No acceptance definition was replaced.

The purpose is to extend the existing synthetic elastic compression instrument
toward contact-driven loading/unloading, permanent deformation and meaningful
separation of energy supplied and energy returned. This matters for the materials
workflow: peak elastic strain energy does not by itself establish irreversible
energy absorption.

## Native solver diagnostics

The new diagnostic launcher records the installed SDK's actual verbose iteration
counts and residuals for every integration step. It captures the additional
`solve_rheology.py` source that defines their scaling, raw stdout and parsed
reports. Missing output remains missing and causes the probe to fail; it is
never interpreted as zero residual or convergence. The first GPU diagnostic at
`reports/mpm-solver-diagnostics-001` executed after the independent local-model
room actors, using exact owned-process dependency records and the common GPU lease.
All **960 integration-step reports** were captured; **822 solves reached their
iteration budget**. Largest reported L2/Linf values were approximately 0.001352 /
0.008272. Residual scaling follows the captured SDK implementation; these values
alone do not establish tolerance satisfaction, a solver defect or numerical
qualification. The independent sensitivity matrix remains failed. The diagnostic
owner exited; no laboratory instrument consumes this experimental process.

The controlled follow-up `reports/mpm-solver-diagnostics-gimp-001` changed only
particle integration from PIC to GIMP, retaining the S2 collider basis and all
other material/solver/cycle settings. All 960 solves reached the 1000-iteration
limit; largest L2/Linf were about 0.001678/0.009937. Elastic residual height strain
was −0.09028, compared with −0.02389 for PIC. This did not resolve the numerical
concern. Both processes exited, and no new numerical matrix is inferred.
`reports/mpm-solver-integration-comparison-001/analyze.py` independently recomputes
cycle work/height and binds equal timestep, inputs, particle masses, production
and SDK source hashes, and the sole changed configuration field. It is a retained
read-only comparison, not a qualified process or laboratory integration.

```bash
vendor/IsaacLab-Arena/.venv/bin/python scripts/probe_mpm_solver_diagnostics.py \
  --integration-scheme pic --collider-basis S2 \
  --output reports/mpm-solver-diagnostics-001
```

The default repeats the same synthetic elastic/plastic controls, 4 s platen
cycle, timestep, material values and solver limits. The exposed SDK alternatives
`gimp` and `pic8` permit later controlled discretization probes; neither is
qualified by being an available argument. A diagnostic probe is not the
timestep/particle/duplicate-world numerical matrix, native-device coupling or
experimental material validation. All three remain separate acceptance layers.

## Implementation and scientific limits

`labenv/mpm_compression.py` uses the installed Newton `SolverImplicitMPM`, with
separate numerical worlds, actual rigid-platen/material contacts and gravity.
Only platen poses are driven. Specimen particles are never prescribed or reset
during a cycle. The two initial synthetic solids are 35 × 30 × 40 mm, 8 g, with
5,376 total material points at 2.5 mm spacing. They share a declared 50 kPa modulus
and differ in authored deviatoric yield stress. They are not measured polymers or
printed structures. Initial material volume and mass are explicit.

The solver exposes pressure-dependent yield and viscosity; see the
[official Newton API](https://newton-physics.github.io/newton/latest/api/_generated/newton.solvers.SolverImplicitMPM.html).
Installed solver/model/rheology sources are captured per run. This uses the
existing stack without claiming shared PhysX/MPM deformable grasping or migrating
the laboratory to a different physics backend.

Platen reaction comes from actual collider impulses divided by the timestep.
The current development revision adds an actual body-pose readback for platen
displacement; earlier probes used the commanded position and do not establish
that correspondence. Work uses interval-mean reaction and displacement. Net work
also includes numerical dissipation, gravity and kinetic effects; it is not
automatically labelled plastic dissipation. Material-parcel extents use an
unclamped integration of actual velocity gradients, kept separate from constitutive
state. SDK render-frame clamping is not used as a scientific measurement.

## Retained probes

| Probe | Actual outcome | Interpretation |
|---|---|---|
| `mpm-cyclic-probe-001` | Two Q1/P0 worlds executed 960 steps with finite contact forces; elastic/plastic peak reactions were approximately 1.586/1.166 N | The elastic control recovered poorly. SDK render frames were not advanced, so the original parcel-frame/height interpretation is limited. Its immutable raw results and separate interpretation record are retained. No qualified contrast |
| `mpm-cyclic-probe-002` | B2/P1d with zero background drag failed on nonfinite state | No result accepted |
| `mpm-cyclic-probe-003` | Same high-order setup reproduced nonfinite state at step 1 | Actual invalid arrays are retained in `failed-state.npz` with a hash and field counts. This does not establish a general solver defect |
| `mpm-cyclic-probe-004` | Interrupted while still waiting for the GPU, before any simulation | Owner identity and absence of a GPU context were checked before cancellation to repair platen measurement. No physical result |
| `mpm-cyclic-probe-005` | Executed 960 steps with actual platen readback and default background regularization; elastic/plastic residual strains were −0.00318 / 0.10272 | Promising bounded recovery/contrast, not numerical qualification or empirical validation |

The fifth probe retains specimen parameters, timestep, rejection criteria and
unclamped measurement handling. Its numerical background regularization is
recorded explicitly. This configuration executed without nonfinite states; that
does not prove a general cause or resolution of the earlier solver failure.

## Numerical matrix evidence

`mpm-cyclic-matrix-001` completed three numerical worlds in each of baseline,
half-timestep and refined-particle cases. All actual pose, contact, finite-array,
source/material identity and recorded-summary checks passed. Six sensitivity
checks failed: elastic residual height changed with timestep/resolution, and both
materials' loading work changed too much. The independent assessment at
`reports/mpm-independent-audit-002` agreed: **190/196 checks passed**, numerical
qualification refused. The runner's own matrix passed 56/62 checks. Neither count
establishes a qualified material provider.

The initial matrix's elastic loading work was approximately 0.01196 J at baseline,
0.02952 J at half timestep and 0.00767 J after particle refinement. These disagree
substantially, so the apparent elastic/plastic contrast cannot yet be used for
laboratory scientific decisions.

`mpm-cyclic-matrix-002` attempted tighter convergence with CR, but the SDK refused
that solver when contacts were active. The original rejection and sources remain
retained; no numerical result was accepted. Matrix 003 now uses supported
`gs-batched` contact solving with 1,000 maximum iterations and 1e-7 tolerance.
Its numerical acceptance limits are unchanged. It completed but failed five checks:
half-timestep elastic recovery, half-timestep elastic loading-work sensitivity,
plastic residual sensitivity and refined-particle elastic residual/loading-work
sensitivity. The independent assessment at `reports/mpm-independent-audit-003`
passed 191/196 checks and refused numerical qualification. Its baseline elastic
loading work was approximately 0.02953 J, versus 0.03895 J at half timestep and
0.02294 J after refinement. No validated laboratory provider is inferred.

## Qualification before integration

The runner's `matrix` stage has predeclared elastic recovery, plastic-vs-elastic
residual contrast, duplicate-world response, mass/world identity, contact,
penetration and timestep/particle-resolution sensitivity checks. The complete set
has not passed. A probe always remains `numerically_qualified: false` even if it executes.
The separate `scripts/audit_mpm_compression.py` now independently recomputes work,
residual height and sensitivity from complete raw frame sequences. It verifies
snapshot parcel extents, actual platen poses, finite constitutive arrays, material
readbacks, world identity and captured sources. It imports neither the simulator
nor the production work integrator or scorer. Analytic and mutation checks cover
measurement failures; those synthetic test observations are not physics evidence.
The retained first probe was independently rejected at
`reports/mpm-independent-audit-001`. No numerical matrix has passed this assessment.
Actual loaded native-device coupling is also still required. Empirical validation
remains a separate requirement.

Use a fresh output and the shared GPU lease:

```bash
vendor/IsaacLab-Arena/.venv/bin/python scripts/qualify_mpm_compression.py \
  --stage probe --output reports/my-mpm-probe
```

Do not consume these development results through the agent's laboratory API.
The existing qualified elastic instrument stays separate until the new provider
passes its own numerical and physical gates.

Assess a completed matrix without changing its original execution artifacts:

```bash
vendor/IsaacLab/.venv/bin/python scripts/audit_mpm_compression.py \
  --run reports/my-mpm-matrix --output reports/my-independent-mpm-assessment
```
