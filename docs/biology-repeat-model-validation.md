# Endpoint repeat-model verification and source compatibility

Updated 22 October 2026. The existing endpoint model remains **empirically
unvalidated**. This study verifies conditional sampling, not biological accuracy,
independent lysate variability, kinetics, fluidics, temperature effects or the AB
domain used in earlier physical repeats.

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

CPU-only, using the existing pinned source checkout:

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
