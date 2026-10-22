# Cyclic material physics — experimental, not qualified

Updated 22 October 2026. The new standalone MPM process is **development work**.
It is not a calibrated material model or a connected native laboratory device.
No plasticity, energy-absorption advantage or successful numerical qualification
is claimed from the current probes.

The purpose is to extend the existing synthetic elastic compression instrument
toward contact-driven loading/unloading, permanent deformation and meaningful
separation of energy supplied and energy returned. This matters for the materials
workflow: peak elastic strain energy does not by itself establish irreversible
energy absorption.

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
| `mpm-cyclic-probe-005` | Queued behind the complete room workflow, with actual platen readback and the solver's default background regularization | Waiting for the GPU is not physical execution or a validated result |

The fifth probe retains specimen parameters, timestep, rejection criteria and
unclamped measurement handling. Its numerical background regularization is
recorded explicitly. Whether that change resolves the failure is unproven.

## Qualification before integration

The runner's `matrix` stage has predeclared elastic recovery, plastic-vs-elastic
residual contrast, duplicate-world response, mass/world identity, contact,
penetration and timestep/particle-resolution sensitivity checks. These have not
passed. A probe always remains `numerically_qualified: false` even if it executes.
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
