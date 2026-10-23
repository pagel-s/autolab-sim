# MPM operator ownership diagnostic

Updated 23 October 2026. This is a structural diagnostic of the experimental
plasticity provider, not a new material, physical cycle or qualified room
instrument. The integrated room instrument remains the bounded 3D Neo-Hookean
elastic/contact provider. MPM numerical qualification remains open.

## Question and setup

Identical isolated specimens diverged under load in the retained full-cycle
controls. This diagnostic asks whether initial geometry partitions, contact
lookups or assembled matrices already connect different native worlds.

The original three specimens and 2.5 mm particle packing are retained at
coincident coordinates with distinct native world IDs. Two kinematic platens
per world overlap the material by 1.5 mm to exercise contact lookup. Friction
markers 0.11, 0.22 and 0.33 independently identify each world's contact query.
This deliberately manufactured overlap is **not** a valid compression-cycle
initial condition and is never used as a cycle result.

The probe assembles the native grid, unconstrained velocity, elasticity and
plasticity operators, then stops. It executes no iterative rheology solve,
eigenbasis transformation, particle advection or simulated-time advancement.
Consequently it cannot establish the root cause of later divergence.

## Correct basis annotation

Attempt `reports/mpm-operator-cpu-001` assembled successfully but failed its
independent assessment. The diagnostic wrongly interpreted interpolated FEM
basis coefficients as literal integer world IDs. The B2 coefficients of the
constant unit function are approximately **64/27**, not one. The original arrays,
failed assessment, sources and owned exit remain unchanged.

Version two retains separate native coefficient arrays for the geometry-world
function and the constant unit function in the same basis and restriction.
The independent NumPy auditor divides these raw arrays and requires integer
labels within eight float32 epsilons (approximately 9.54e-7). This bound concerns
label arithmetic only. The original **2% physical-response limits are unchanged**.
The recovered labels must agree with every native packed environment offset.

## Completed CPU result and GPU boundary

`reports/mpm-operator-cpu-002/independent-assessment.json` passed **20 checks**:

- 3,267 velocity nodes, 4,608 strain nodes and 8,064 collider nodes belong to the
  expected three geometries and packed partitions; label-roundoff error was zero.
- Actual particle, body, shape and collider identities match those worlds.
- Each world exercised 336 active collider nodes with its own friction marker.
- The strain, compliance and collider matrices contain **zero nonzero off-world
  blocks**, with nonzero rows exercised in all worlds. The captured native block
  shapes are respectively 1×3, 6×6 and scalar. The strain matrix at this stage is
  the divergence Jacobian, not an assumed 6×3 storage representation.

The native CPU assembly exited zero under
`reports/mpm-operator-cpu-owner-002`. Both the application sources and nine
actually imported SDK source modules are captured; SDK bytes were unchanged
through assembly. Raw block-CSR storage, native dimensions and optional active
row counts are retained. The independent assessor rejects even a nonzero
cross-world entry of 1e-20, missing worlds, empty operators, bad collider IDs,
incorrect contact markers, changed evidence and qualification upgrades.
Sixteen adversarial software tests cover these boundaries.
Full software qualification 136 passed 652 tests, with unchanged sources and no
failures/errors/skips. Earlier sandbox qualification 135 is preserved with 51
local-socket permission errors; the unchanged host suite passed.

**CPU assembly isolation does not prove GPU isolation or full-cycle correctness.**
The identical GPU mirror is frozen at `reports/mpm-operator-gpu-001`, under
owned supervisor **035**, waiting after exact revised-procedure supervisor **034**.
The ordinary exclusive GPU lease remains mandatory. No GPU result is claimed
from the queued state. The separate nine-case full-cycle solver diagnostic stays
unchanged, including failures and strict response criteria.

## Reproduce

Use fresh output directories:

```bash
taskset -c 16-31 vendor/IsaacLab-Arena/.venv/bin/python \
  scripts/run_owned_command.py --output reports/my-operator-owner -- \
  vendor/IsaacLab-Arena/.venv/bin/python \
  scripts/probe_mpm_operator_isolation.py \
  --device cpu --output reports/my-operator-snapshot
```

CPU mode hides CUDA before importing Warp and does not acquire the GPU lease.
For a GPU mirror use `--device cuda:0`; `--after-owner-record` can wait for an
exact predecessor generation. Never change captured sources while a queued or
running probe owns them. Reassess completed evidence with `audit_run` from
`labenv.mpm_operator_audit` and preserve the resulting report separately.

Next: finish all three full-cycle solver modes, compare their unchanged isolation
criteria, and inspect the GPU snapshot. Initial CPU assembly is ruled out only
for this exact manufactured snapshot; later eigenbasis, iteration, convergence
and advection remain possible sources requiring direct evidence.
