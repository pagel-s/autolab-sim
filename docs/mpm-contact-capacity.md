# Native MPM contact-capacity diagnosis

Updated 23 October 2026. The CPU diagnostic completed; the separately versioned
full-cycle comparison is queued. Neither qualifies plasticity, empirical material
behavior or native-room MPM integration.

## Exact saved-state reconstruction

`reports/mpm-contact-capacity-003` reconstructs eight saved native states from
each of the baseline and refined-particle attempts in GS refinement 001. It uses
the installed Newton/Warp CPU implementation to rebuild the original fixed-grid
geometry, own-world quadrature, contact-basis restriction and collider rasterizer.
The source, saved particle/body inputs, exact native indices, basis node identity,
signed distances and collider ownership are captured. It performs no material
integration or force solve.

The 48 assemblies (two packings × eight snapshots × three bases) passed **210
array/identity/capacity/own-world checks**. `pic8` can omit contact-basis nodes:
up to 733 of 8,064 particles at baseline and 3,139 of 27,216 refined particles.
The actual quadrature maximum rises to 12 points per cell. `pic27` and uncapped
`pic` represent all particles in these snapshots.

However, **none of the omitted particles are native rasterized contact candidates
in any of the eight sampled states**. The missing nodes are interior/noncontact
in those observations. This is negative evidence against the proposed direct
lost-contact explanation at those states. It does not establish a force loss,
root cause or numerical fix, nor exclude unsampled transient or assembly-order
effects.

Attempt 001 failed because the probe did not initialize the SDK velocity fields
before interpolating its collision matrix. Its owned nonzero exit and source
capture remain preserved. Corrected attempt 002 examined three snapshots and
passed 80 checks; attempt 003 deliberately expanded the inspected times. The
original MPM process and SDK files were not changed.

Run a new CPU reconstruction with a fresh output directory:

```bash
vendor/IsaacLab-Arena/.venv/bin/python scripts/run_owned_command.py \
  --output reports/my-contact-capacity-owner/command -- \
  vendor/IsaacLab-Arena/.venv/bin/python scripts/probe_mpm_contact_capacity.py \
  --output reports/my-contact-capacity
```

The probe explicitly selects CPU and hides CUDA; it leaves the simulation GPU
available. The original physical source archive is required. Kernel cache files
are reproducible intermediates, not experimental evidence to publish.

## Reserved full-cycle comparison

Owner **051**, `reports/development-owned-qualification-051/launch.json`, is
verified waiting after owner 047's original GS convergence matrix. Its source
and design are frozen at `reports/mpm-contact-capacity-cycles-001`.

The new process module is a versioned derivative. It differs from
`mpm_compression.py` only in its description and accepted capacity selectors;
the original source remains unchanged. Two refined duplicate elastic specimens
undergo the same four-second loading/unloading/settling cycle, once with `pic8`
and once with uncapped `pic`. Both use GS, 5,000 iterations, the existing 1e-7
solver tolerance, unchanged dimensions/materials and the original **2% duplicate
peak-force control**. Actual residual reports are retained.

The separate assessor reconstructs measured work, peak forces, material readbacks,
world identities, native time/pose observations and clean owned-worker exits.
The two peak-force controls may pass or fail. Passing this bounded comparison
would not replace the original full refinement/material-contrast matrix or prove
that capacity truncation caused its failure. The current evidence does not
support describing this as a contact-loss repair.

Four targeted tests passed: disjoint particle/raster identity accounting,
substituted/missing identity refusal, independent SI loading-work reference, and
missing/nonfinite/substituted native observations. This software evidence is
separate from the pending GPU execution.
