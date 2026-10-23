# Reserved source prior and the experimental-tool boundary

Updated 23 October 2026. The reserved fit has executed and **failed its source
prediction screen**. A reusable source-trained GP and explicit diagnostic/refusal
interface now exist. No LLM, GPU laboratory or physical experiment ran in this
increment; predictive uncertainty remains an open goal.

## Frozen fit and actual assessment

[Reservation 001](../reports/materials-transfer-reservation-001/reservation.json)
was created before fitting. It assigns geometry-disjoint roles: 360 campaign-1
geometries for training, 120 campaign-2 geometries for calibration and 120
campaign-3 geometries for assessment. Assessment excludes every geometry in the
preceding random-panel study. Those original reservation flags remain unchanged
because they describe the reservation time.

The [fit design](../configs/materials.transfer-fit.json) fixes the RBF kernel,
length scale 0.5, diagonal regularizer 1e-6, training-only feature/target
normalization, log1p(J/kg) target, 90% residual-calibration target and 0.05
log-space standard-deviation floor. Before this assessment it also declares an
engineering screen: at least 90% coverage and median interval width at most twice
the observed score. This is a workload-specific screen, not a statistical or
physical guarantee. The constant training-log-mean baseline receives its own
calibration on the same calibration geometries.

The [completed fit](../reports/materials-transfer-001/run.json) retains exact
inputs, source bytes, training records, factor/weights, calibration and assessment
predictions. Model and calibration hashes were frozen before assessment.
[Independent review](../reports/materials-transfer-review-001/qualification.json)
passed **19 reconstruction checks**, using a separate GP linear solve and
independent source, normalization, quantile, interval and screen arithmetic.
These checks do not turn a failed prediction into a successful one.

| Method | Coverage | Median width / observed score | Mean absolute log1p error | Screen |
| --- | ---: | ---: | ---: | --- |
| Source-trained prior | 105/120 (87.5%) | 21.44 | 1.589 | Failed |
| Constant baseline | 105/120 (87.5%) | 2.37 | 1.000 | Failed |

The GP was worse than this baseline on these descriptive error/width metrics.
No parameters or screen thresholds were adjusted after these outcomes. The
assessed 120 geometries are now revealed developmental evidence; further model
changes require a separate assessment before claiming held-out improvement.
Published-data prediction does not establish new-material discovery, independent
manufacturing batches, liquid/solid simulation fidelity or adaptive-agent benefit.

## Reusable, explicit tool behavior

`FixedMaterialPrior` fits an offline prior and predicts from public geometry
only. Serialized training arrays and factors are checked; accidentally attached
outcome fields do not affect queries. It never opens an evaluation table during
prediction. The independent assessor separately reconstructs the source fit.

`AssessedMaterialPrior` exposes two explicit query modes:

- `selection` refuses this model with `source_predictive_screen_failed`, returning
  no candidate recommendation or substitute policy.
- `diagnostic` returns raw predictions and explicitly unqualified source intervals.
  It does not claim confidence coverage or adaptive/physical qualification.

There is also a measurement-domain check. BEAR author-reported absorbed energy
per mass is different from the furnished-room instrument's elastic strain energy
at 8% compression, despite both using J/kg. The tool refuses that incompatible
domain even for a diagnostic query. Evidence changes after loading invalidate
the assessment; cached approval cannot silently survive changed model bytes.

Actual CPU tool calls retain the refusal and explicit diagnostic modes in
`reports/materials-prior-refusal-002` and `reports/materials-prior-diagnostic-002`.
An initial domain-refusal record incorrectly equated requested diagnostic mode
with actual predictor invocation; that record is preserved separately, and the
subsequent corrected record `materials-prior-domain-refusal-002` and actual CLI
regression distinguish a refusal from inference. Full software qualification 140
passed **677 tests**, with unchanged sources and no failures/errors/skips;
fourteen targeted tests cover this provider, source audit and tool boundary.
No actor decision or physical recovery is inferred from these tool contracts.

To inspect the model with a fresh output directory:

```bash
vendor/IsaacLab/.venv/bin/python scripts/query_materials_prior.py \
  --fit reports/materials-transfer-001 \
  --candidates reports/materials-prior-request-001.json \
  --mode diagnostic --output reports/my-source-prior-diagnostic
```

Omit `--mode diagnostic` to observe the selection refusal. Set
`--measurement-kind native-spatial-elastic-at-eight-percent` to observe a domain
refusal. These are local numerical queries, not a simulated laboratory run.

## Next development

The source prior remains disabled for trusted selection. The central development
priority is still actual local-model diagnosis and revised execution protecting
experimental conclusions, with observation-dependent workflows and complete
mobile-lab transfer. Adaptive acquisition, useful predictive uncertainty and
the NVIDIA/physics stretch qualifications remain in scope. This negative fit
does not replace those requirements or establish rehearsal benefit.
