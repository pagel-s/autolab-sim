# Endpoint repeat-model verification and source compatibility

## Physical optical attempt and shutdown repair, 23 October

Attempt `biology-optical-jobs-001` executed its reference physical plate workflow,
two finite source scans and archive, then its native process exited zero. SDK
fast shutdown inside `SimulationApp.close()` bypassed the caller's remaining
Python statements. The original `run.json` therefore still says
`running_physical`, and no successful qualification is inferred from that field
or exit code. Its episode, seven native images and original sources are preserved.

A post-exit independent review passed nine evidence checks and failed the required
terminal-receipt check. It reconstructed **39 distinct reaction wells and 78
technical observations across two reader jobs**, with zero new preparations.
It did not upgrade the attempt to a qualified run or empirically valid biology.

The qualifier now separates an owned native worker from the assessment parent.
The worker persists a completed or failed physical receipt before calling SDK
close. The parent requires that exact worker's completed owned exit, unchanged
sources and completed receipt before running the independent scientific/device
audit. A zero exit after a failed receipt is rejected. Three regression tests
exercise the actual early-exit boundary, failure preservation and owner matching.
Full software qualification 146 passed **755 tests**, with unchanged sources and
no failures, errors or skips.

Fresh attempt `biology-optical-jobs-002`, owner **040**, completed after exact
campaign **039**. Its owned worker exited normally after leaving the pre-shutdown
receipt, and the separate independent assessment passed **10 / 10 checks**.
It qualified three actual contact transfers, device loading and two finite source
scans: **39 reaction wells and 78 technical observations**, with **zero new
preparations**. The root `run.json` label remains
`physical_completed_unassessed` because the parent writes the separate terminal
`qualification.json`; that label alone neither proves nor disproves qualification.
The original failed attempt is not rewritten. This repair does not create
independent biological preparations, reaction kinetics or an autonomous decision.

The new [agent-selected repeat campaign](biology-agent-repeat-campaign.md) connects
actual local-model experimental decisions to fresh physical
prepared-plate episodes, a finite preparation budget, matched controls and an
independent cross-stage audit. It was frozen and launched on 23 October; its
first decision is made on CPU before requested physical work waits for exact
owner **047**. The actual local 30B model requested an independent prepared plate
in two completed inference calls; its retained request review passed **54
checks**. Physical review then found overlapping unused racks in the inherited
multi-plate scene. Exact owner **048** was deliberately retired before physics,
with cleanup checked and its request preserved. Fresh owner **053**, output
`biology-agent-repeat-002`, uses the clean four-station scene and a new actual
model request. It predeclares mass-scaled support, complete station/finger load
channels and release evidence. The fresh actual model also requested a plate;
its separate retained request review passed **57 checks**. Pending requests are not completed physical
repeats. The endpoint model's failed empirical screen and all biological
limitations remain explicit.

Updated 23 October 2026. The existing endpoint model remains **empirically
unvalidated**. Exact-recipe, control-bearing comparisons now provide substantially
more compatible evidence, and the existing conditional intervals cover too few
of those source observations. Sampling integrity does not establish biological
accuracy, independent lysate variability, kinetics, fluidics or temperature effects.

## Matched controls and finite optical acquisitions

`configs/biology.matched-panels.json` predeclares three conditioning cohorts
(AB, PS and DH5), four comparison-panel views and their original source bytes.
Controls follow all **16 numeric recipe fields**, rather than transferring well
letters from one plate to another. Each selected panel contains thirteen groups,
including its matched background and reference. The other 102 rows of each full
conditioning table stay excluded by the declared well selection. Source-rejected
readings and uncertain well assignments stay explicit.

`reports/biology-matched-panels-001` generated **4096 simulated preparations per
lysate, 12,288 total**, using the unchanged endpoint sampler, batch CV 0.08 and
noise floor 0.02. Predictions were frozen before scoring each cohort's comparisons.
This is a developmental source comparison, not blinded validation or a fitted
replacement model. The independent assessment verified 125 source, lineage and
sampling checks. The result is negative for the present predictive assumptions:

| Comparison | Inside nominal 95% conditional interval |
| --- | --- |
| Raw matched recipe-group means, including controls | **7 / 52 (13.5%)** |
| Control-normalized candidate means | **10 / 44 (22.7%)** |

These are descriptive coverage counts. The four panel views come from **two raw
acquisition records**; three views share the ORI control plate. They cannot be
treated as four independent experiments or 52 independent batches. Independent
lysate-batch identities are not established. The report includes each cohort and
raw-acquisition cluster separately. No uncertainty parameter was widened after
seeing the errors, and these data cannot subsequently become an untouched test set.

`SourcePanel` implements the selected source-provider interface. `RawAcquisition`
binds each processed endpoint to the original **fifth** optical readout.
`RecordedReaderSequence.result(sample_id, job_id)` returns one of the five
original ordered source scans: the same job is cached, another job advances one
scan, and a sixth acquisition is refused. A new job does not create a preparation.
The original column names `Time_1`–`Time_5` do not establish elapsed times or a
kinetic response. Raw observations are separate from processed accepted endpoints.

Across the four views, the retained twenty reader-job handles represent ten
distinct source scans, **156 distinct reaction wells and 780 technical
observations**, with **zero newly generated preparations**. Aliases and overlapping
views are deduplicated by original raw-acquisition hash, scan and well, not by job
name. The separate stochastic provider retains `simulated_repeat` provenance.
These new interfaces and this CPU study have not been qualified in a fresh
physical lab episode; the earlier physical repeats retain their original scope.

The new `cell_free_optical` provider is now connected to per-sample device jobs.
`configs/biology.optical.environment.json` defines incubation, two reader jobs
while continuously loaded, and archive. Steps selecting the same panel share
one finite scanner. A sample's provider overrides determine its actual source
and job duration; they are not silently replaced by the global provider kind.
Completed `read_result` calls do not reacquire a scan.

The public response exposes `plate_record_id`, `readout_id`, `scan_index` and
`groups` with stable reaction identities. The measurement pager supports these
groups. Opaque plate/well identities remain stable across jobs and overlapping
panel views; raw source paths, source checksums and source text remain private.
Values retain `raw_reported` or `instrument_unusable` quality and are not silently
promoted into processed accepted endpoints. Seven targeted contract tests passed,
including an independent reconstruction directly from the original CSV bytes.

`scripts/qualify_biology_optical_jobs.py` will exercise these semantics with the
actual fixed-arm plate scene, driven drawers and contact monitoring. Its separate
auditor checks three contact transfers, bilateral grasps, supported placements,
continuous reader loading, the two original scans and cached responses. Sources
and inputs freeze before its optional exact-owner dependency wait; the GPU lease
is acquired before starting Isaac. A queued run is not physical qualification.
It does not test general liquid handling, mobile biology execution, a learned
controller or scientifically useful agent-selected repeat decisions.
The declared managed attempt is `reports/biology-optical-jobs-001`, frozen under
owned supervisor 033 after exact MPM owner 032. Its immutable design captures
eighteen source files and twenty-nine inputs; live `run.json` and owned exit/log
remain separate. Host observation verified the actual waiting process generation.
No physical result is claimed while queued. Full CPU software qualification 131
passed 636 tests with unchanged sources and no failures, errors or skips.

`reports/biology-matched-auditor-mutations-002` passed twelve checks, including
nine retained mutations: changed optical values, invented preparations, renamed
source plates, changed revisions, scans counted as reactions, duplicate preparation
identities, altered sampled means, recipe substitution and promoted coverage.
The baseline assessment and original evidence are byte-bound to current auditor
sources. The original study and the first mutation assessment remain unchanged.
Readiness separates this characterization pass from the still-open empirical
prediction gate.

The next biological-model work needs explicit preparation/batch effects and
source-moment uncertainty, with further compatible independent data reserved
before fitting. Its value must be assessed in scientifically consequential
repeat/control decisions. Replaying more scans does not supply that evidence.

## Earlier ORI sampling study

`configs/biology.repeat.validation.json` pins the study. The production sampler
generated **4096 distinct preparation identities** across 13 ORI conditions, with
three simulated readings per condition. Shared batch CV 0.08 and noise floor
0.02 are authored assumptions. Rereading one preparation returns the same data.

`reports/biology-repeat-validation-001` passed 15 independent checks. The auditor
reconstructs conditioning statistics from original CSV bytes, checks analytic
means/variances/shared-preparation covariances through fourth moments, binds every
matrix entry to its raw triplicate, and verifies stable rereads. Source-moment
estimation uncertainty is not modelled. This qualifies the sampling implementation
conditional on its assumptions, not empirical prediction.

## Insufficient compatible empirical evidence

Ten indexed author tables AL1–AL10 were pinned before sampling. Matching used all
**16 numeric recipe fields**, treating decimal-equivalent strings identically.
Only **one exact matched condition**, on AL6, exists; 1132 other rows lack a
conditioning-recipe match. An apparently similar AL2 row differs in potassium
glutamate. That field was not dropped to increase overlap.

The single eligible mean was approximately **4752.7 fluorescence units**, outside
the nominal 95% conditional interval **4941.0–6787.8**. One observation cannot
estimate coverage. Matched reference/background controls were absent, so no
normalized candidate-coverage estimate exists. This is insufficient compatible
evidence, not validation across ten plates or proof of universal model failure.
Indexed source plates are not asserted to be independent lysate batches or new
experiments. Original revision: `52816965250802a9243183ee391da7c09f08f069`.

Every exclusion is retained. Duplicate representations, ambiguous same-recipe
rows, rejected slots and copied conditioning observations cannot count as new
independent preparations. Auditor qualification at
`reports/biology-repeat-auditor-mutations-002` passed six checks: altered means,
duplicate preparation IDs, invented rereads and changed conditioning statistics
fail their intended checks; original evidence stays unchanged. Mutated bytes,
source and audit reports are retained for reconstruction. Earlier ad hoc mutation
attempt 001 remains separate.

## Reproduce

CPU-only, using the existing pinned source checkout. The current three-lysate
study and its independent mutation controls:

```bash
taskset -c 16-31 vendor/IsaacLab/.venv/bin/python -X faulthandler \
  scripts/characterize_biology_matched_panels.py \
  --output reports/biology-matched-panels-002
taskset -c 16-31 vendor/IsaacLab/.venv/bin/python -X faulthandler \
  scripts/qualify_biology_matched_audit.py \
  --study reports/biology-matched-panels-002 \
  --output reports/biology-matched-auditor-mutations-003
```

These commands do not acquire the GPU. Use new output directories and retain
failures. Source revision `52816965250802a9243183ee391da7c09f08f069` belongs to the
[author repository](https://github.com/brsynth/active_learning_cell_free/tree/52816965250802a9243183ee391da7c09f08f069)
for the [published cell-free workflow](https://www.nature.com/articles/s41467-020-15798-5).
No source is downloaded or substituted automatically.

To qualify the new optical job integration, after the existing GPU queue is clear:

```bash
taskset -c 16-31 vendor/IsaacLab/.venv/bin/python -X faulthandler \
  scripts/run_owned_command.py --output reports/biology-optical-owner-local-001 -- \
  vendor/IsaacLab/.venv/bin/python -X faulthandler \
  scripts/qualify_biology_optical_jobs.py --output reports/biology-optical-jobs-local-001
```

This command requires the approved Isaac runtime and the shared GPU lease. It
freezes configuration, source tables, adapter code and local scene assets before
starting physics; failures retain an owned exit/log and partial episode when
available. A fresh output is mandatory. The maintained readiness gate separately
requires the declared managed run's completed owned exit and independent audit.

To reproduce the earlier ORI-only study:

```bash
vendor/IsaacLab/.venv/bin/python scripts/characterize_biology_repeats.py \
  --output reports/biology-repeat-validation-002
vendor/IsaacLab/.venv/bin/python scripts/qualify_biology_repeat_audit.py \
  --study reports/biology-repeat-validation-002 \
  --output reports/biology-repeat-auditor-mutations-003
```

Use fresh directories. No source is downloaded or substituted automatically.
The provider's `simulated_repeat` provenance and unvalidated label are unchanged.
A useful empirical study needs compatible independent preparations and controls,
with evaluation split and uncertainty model declared before fitting. Widening
recipe matches after seeing prediction error would not supply that evidence.
