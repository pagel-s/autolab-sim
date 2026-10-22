# Native adaptive materials campaigns

This connects the published Crossed Barrel library to native mobile laboratories.
The scientific agent chooses specimens. Reference robot and instrument skills
execute each selection. This is historical compression replay coupled to actual
simulated handling and force weighing, not new compression data or a simulation
of printed-structure buckling/fracture.

## Execution and information boundaries

1. The cached local model receives public geometry, previous retrieved J/kg
   scores, remaining budget and fixed-GP estimates. Every available specimen is
   selectable. A second choice in a batch sees its earlier reservation, with no
   invented measurement or GP observation. Numbered-choice grammar supplies syntax.
2. The selected identities freeze a private per-world specimen file. Isaac's
   actual mass and inertia setters provision the bodies; PhysX getters record
   the applied values. Inertia is computed for the existing 35 × 30 × 40 mm
   uniform cuboid. It is not the inertia or shape of a reconstructed printed part.
3. Each native robot performs preparation → measurement → archive with contact
   grasp/lift/deposit checks. A public-sensor reference policy inspects support,
   withdraws it when the observed load-sharing fraction exceeds 2%, and acquires
   fresh mass. It never reads the private target mass.
4. `compression_test` starts a published-record job only for an actually loaded,
   released specimen. It takes no controlled-force parameter. Full SI curves
   are stored as artifacts; public retrieval releases reported absorbed energy,
   curve diagnostics, identity and checksums. The constitutive-domain field is
   explicitly unassessed for replay, rather than a fabricated positive result.
5. Only finished public retrievals enter the next acquisition batch. Scores use
   the actual balance reading: no constant-body reading is rescaled to the source
   mass. Hidden source masses/outcomes and final validity/regret remain separate.
   Reference analysis recommends the best measured tested candidate.

The default six-test/twelve-candidate run uses three batches of two complete
native labs. Model and simulator use the GPU sequentially. If all trials finish,
the six acquisition decisions use 0, 0, 2, 2, 4 and 4 previous measurements.
Failed or truncated trials consume budget without supplying phantom results.
New physical sessions explicitly provision external-library specimens between
batches; this does not model in-scene printing or physical library retrieval.

## Run, inspect and audit

Use a fresh directory and the pinned Python with NumPy:

```bash
vendor/IsaacLab/.venv/bin/python scripts/run_native_materials_campaign.py \
  --split validation --seed 403 --budget 6 --candidate-count 12 --batch-size 2 \
  --output reports/native-materials-campaign-my-run

vendor/IsaacLab/.venv/bin/python scripts/audit_native_materials.py \
  reports/native-materials-campaign-my-run

# Requires a completed campaign with a passing independent audit.
vendor/IsaacLab/.venv/bin/python scripts/qualify_native_materials_auditor.py \
  reports/native-materials-campaign-my-run \
  --output reports/native-materials-auditor-my-run
```

`--stage balance` is a smaller instrument fixture, not complete mobile execution.
`--no-cameras` retains actual pose/command evidence without producing images.
`--acquisition gp_ucb` selects the public reference algorithm; the default uses
the pinned cached 4B checkpoint. No external endpoint is accepted. Each owning
coordinator holds the inherited GPU lease and shuts down its own services.

The materials-scientist view shows choices, reservations, past-observation counts,
measured performance, costs and links into each native batch. The native lab wall
shows actual cameras, commands, custody, source replay and separate scientific
scores. A running report alone is not proof of live execution. After updating
server code, restart the observer; independently owned GPU jobs continue.
The materials view separately verifies matching OS coordinator arguments. Its
selectable source-curve panel checks artifact bytes against the recorded SHA-256
and labels force versus machine displacement. It links the actual curve, source
specimen, contact-derived mass and author-reported absorbed energy; the plotted
machine-coordinate integral is not silently substituted for the reported energy.

```bash
python3 scripts/serve_research.py --port 8788 --operator
```

In **Native lab wall → Launch and manage physical experiments**, choose
**Materials scientist · parallel mobile labs**. This bounded preset fixes the
six-of-twelve campaign and batches of two complete mobile labs. Its **Inspect**
link opens the materials-scientist view. The separate single-cell preset remains
available. Launch/queue/owned cancellation was checked through the actual browser
at `native-materials-operator-review-001`; that queue check ran no experiments.
Completed operator campaigns are independently re-audited before displaying
completion. Invalid conclusions and unscored truncations remain separate states.

The independent audit checks actual SDK mass/inertia readbacks, contact-derived
measurements, public-only causal acquisition contexts, unchanged model choices,
actual checkpoint responses/usage, curve bytes/SI conversion, completed physical
custody, original source identities and independently computed recommendation
regret. Explanations remain unverified model statements. Posterior uncertainty is
not calibrated by these checks, and no acquisition advantage is assumed.
The mutation qualifier changes temporary copies to probe future-result leakage,
substituted selection, an incorrect 8 g body claim, a rescaled public measurement
and a changed normalized curve whose claimed digest is also updated. Original
records remain unchanged. Writing the qualifier does not itself qualify these
checks; its completed report is separate evidence.

## Current qualification

- `native-specimens-fixture-001`: **47 checks passed**, two valid source jobs.
  PhysX readbacks were 1.5600 g and 7.4933 g with their respective cuboid inertias.
  Initial load-sharing readings became fresh contact readings matching both
  declared masses. No mass rescaling was applied.
- `native-specimens-mobile-001`: **49 checks passed**, both complete mobile
  workflows valid, 55,960 physics steps and zero monitored workstation contacts.
  Actual grasp, transport, weighing, source retrieval and archive custody were
  checked for both masses.
- `native-materials-campaign-001`: first batch finished with one valid trial and
  one unscored budget truncation. Actual force-window refusals were repeated
  twelve times because the equipment reference policy omitted the diagnostic
  branch after an initial refusal. The acceptance limit stayed at 2%; observed
  span was about 2.35%. The next two model choices correctly used only the one
  retrieved score. Their physical batch was deliberately interrupted; all data
  and the interruption note are preserved.
- `native-materials-campaign-002`: fresh development qualification after adding
  the missing refusal → inspect → intervention path to the equipment reference
  policy. Model choices are not substituted and measurement limits are unchanged.
  Its first batch passed **49 checks**, with two valid full mobile workflows
  across 58,008 physics steps. Candidate 03's refused initial acquisition was
  followed by real inspection, withdrawal and a fresh 4.2761 g measurement;
  candidate 00 produced a fresh 3.0122 g measurement. The second acquisition
  batch used exactly these two observations and reserved candidates 01 and 05.
  The full campaign subsequently completed all six trials: **221 audit checks
  passed**, six scientifically valid outcomes, zero invalid/unscored outcomes and
  zero monitored workstation contacts. Three two-world batches executed 170,336
  shared physics steps in total. Acquisition used 0, 0, 2, 2, 4 and 4 prior
  completed observations. Twelve real model calls consumed 26,209 input and 684
  output tokens; measured inference time was 13.19 seconds. End-to-end execution
  took about 50 minutes including startup, rendering and IO; no throughput
  comparison is inferred.
  Reference analysis recommended candidate 03 at 9,051.2 J/kg, correctly the best
  tested specimen and 9.28% below the best source candidate in this catalog.
  Selection, not robot recovery/analysis, was model controlled.

`native-materials-auditor-004` refreshed the qualification after adding the loading
recovery auditor dependencies and passed **seven checks**: passing baseline, all five
targeted semantic rejections, and unchanged original input bytes. The first
qualifier had a list/iterator error; its repair exposed that the initial changed
selection also duplicated an identity. A fresh probe swaps two distinct choices
and verifies rejection without an exception. Both unsuccessful qualifier attempts
are retained, as is the earlier passing `native-materials-auditor-003`.
No physics rerun or original evidence edit was needed.

These source split names select published archive campaigns. They are being used
for engineering qualification here, not a policy-untouched held-out evaluation.
The initial model explanations refer to already tested/high-performance candidates
with zero released measurements. Those unsupported statements are retained and
labelled unverified; authorship does not establish factual correctness.

The two early range fixtures retain a generic `assay_force_N` report field from
the numerical runner. It did not control the historical test. Their actual job
parameters contain only specimen/source identity. Current recorded-mode code
omits that misleading generic field. Raw records are preserved.

The variable-specimen instrument declares a 5 mN minimum loaded contact and
1–50 g input range; these are engineering limits, not empirical calibration.
Actual qualification is only the stated source specimens and workflows. Balance
window, motion and released-gripper checks retain their existing thresholds.
Native learned manipulation, new layouts, material deformation, empirical
validation and broader adaptive experimentation remain in the overall tracker.
