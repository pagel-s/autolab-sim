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

Owners **047** and **051** were deliberately stopped while still queued to
prioritize actual scientific decisions and the full native room port. Exact
supervisor/child generations, absence of GPU workers, and interrupted terminal
receipts are preserved in `reports/queue-priority-science-001`. Their frozen
sources and designs remain at `reports/mpm-gs-convergence-001` and
`reports/mpm-contact-capacity-cycles-001`; neither is a completed numerical run.

Fresh owner **068** runs the identical GS convergence matrix after exact owners
053, 057, 060 and 066 have exited. Fresh owner **069** runs the identical
contact-capacity cycle comparison after those owners and 068. At admission both
were verified waiting after 053, with **no numerical child started**. Consult
their barrier `runtime.json` for current execution state. The fresh output paths
are `reports/mpm-gs-convergence-002` and
`reports/mpm-contact-capacity-cycles-002`.

The new `mpm_priority_barrier` wrapper freezes original application/SDK byte
hashes, original designs, predecessor evidence and each exact dependency launch
record before waiting. It supervises the unchanged runner as a separately owned
child and checks that the generated numerical design remains byte-identical.
Three boundary tests cover all-owner ordering, source/dependency substitution
refusal, and numerical-limit substitution refusal. Owner exit establishes
resource ordering only; each numerical assessor still decides its own result.

Subsequent scheduling update: owners 068 and 069 were also deliberately retired
while waiting, before any numerical child started, so they could not advance on
the intentional retirement of the original zero-work adaptive actor060. That
source-admission repair and exact owner interruptions are preserved in
`reports/adaptive-source-admission-retirement-001`. Fresh numerical admissions
078/079 are held until the new native full-port and interactive admissions exist,
so their explicit resource dependencies can include those higher-value runs.
Their numerical sources, SDK, inputs and response limits remain unchanged; this
is resource ordering rather than a changed material hypothesis or a completed
numerical result.

Fresh owners **078/079** are now admitted after the final higher-value source
admissions. Owner078 (`reports/development-owned-qualification-078/launch.json`)
waits exact owners044, 053, 057, 087, 086 and 088 before the unchanged matrix;
owner079 waits those owners and078 before the unchanged capacity cycles.
At admission both were verified waiting044 with **no numerical child started**.
Their future output paths are `reports/mpm-gs-convergence-003` and
`reports/mpm-contact-capacity-cycles-003`. Their frozen barrier admissions retain
the original047/051 source/design/SDK hashes and both rounds of intentional
queued-retirement lineage. Exit still establishes resource ordering only.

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
