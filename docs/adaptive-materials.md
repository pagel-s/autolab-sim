# Budgeted adaptive materials experiments

The new [source uncertainty assessment](materials-predictive-uncertainty.md)
provides exact calibration/assessment separation and independent numerical
reconstruction. Its first residual profile failed the full nominal-coverage
target and produced very broad intervals; it is **not enabled** in this selector.
A geometry-disjoint replacement-model reservation is frozen before fitting.
Actual adaptive uncertainty and useful model-directed analysis remain open.

The finite-library campaign now exposes a reusable acquisition tool that chooses
the next specimen using public geometry and retrieved measurements. It fits a
fixed RBF Gaussian process to standardized `log1p(J/kg)` and selects posterior
mean plus a declared uncertainty allowance, after two geometric initialization
points. This reference controller is inspired by
[Srinivas et al., ICML 2010](https://icml.cc/Conferences/2010/papers/422.pdf).
Its fixed uncertainty multiplier does not inherit a calibrated confidence or
regret guarantee from that paper.

Selection consumes the campaign's experiment budget. Instrument results reach
the tool only through completed public laboratory retrievals. Final regret uses
the private, checksum-pinned published-data catalog; it never enters acquisition.
The candidate catalog and scientific workflow remain replaceable interfaces.

```bash
vendor/IsaacLab/.venv/bin/python scripts/run_adaptive_materials.py \
  --split test --seed 401 --budget 6 \
  --output reports/adaptive-materials-my-run
```

[Validation campaign](../reports/adaptive-materials-validation-001/qualification.json)
and [test campaign](../reports/adaptive-materials-test-001/qualification.json)
each completed six experiments from a twelve-candidate catalog, retrieved and
analyzed curves, and selected the catalog's best recorded candidate. These are
two small recorded-data contract executions, **not native physical campaigns**,
an LLM acquisition result, an improvement study or a new-material discovery.
No policy tuning occurred between the two runs.

`--physics` connects the existing fixed-cell executor and now acquires its own
GPU lease, publishes per-trial progress and saves actual station PNGs. The
[three-trial physical pilot](../reports/adaptive-materials-physics-pilot-001/campaign-audit.json)
passed 24 independent checks: actual force weighing, physical completion and
public retrieval of the checksum-pinned published curves. The separate
[six-trial physical test campaign](../reports/adaptive-materials-physics-test-001/campaign-audit.json)
passed 42 checks and recommended its twelve-candidate catalog's best recorded
structure. This is one small reference-policy execution, not an acquisition
advantage or discovery. Specimens are
provisioned through explicit external-library resets, not in-scene fabrication.
Next integration targets are LLM selection among uncertainty/budget tradeoffs,
rehearsal-conditioned experiment choice, controls, native mobile handling and
larger held-out evaluations with calibrated predictive uncertainty.

```bash
vendor/IsaacLab/.venv/bin/python scripts/run_adaptive_materials.py --physics \
  --split development --seed 402 --budget 3 --candidate-count 4 \
  --output reports/adaptive-materials-physics-my-pilot
```

Use the pinned runtime above for both contract and physical acquisition; the
system Python need not contain NumPy. The physical pilot is a coupled
recorded-materials workflow, not a deformation/fracture model. Its acquisition
receives only completed public retrievals; full source curves and private
evaluation remain in the separate campaign evidence archive.

## Real-model specimen selection

The new model interface chooses the next unconsumed specimen from public geometry,
completed measured scores, the remaining budget and GP posterior estimates.
Every available unconsumed candidate remains selectable. Numbered-choice grammar
supplies syntax only; no reference choice replaces the model's choice. The model
provides a public explanation in a separate costed call. Bounded reference skills
perform handling, curve analysis and the final best-tested recommendation.
This is model-directed acquisition, not a model controlling all laboratory skills.

```bash
python3 scripts/run_materials_scientist.py \
  --split validation --seed 403 --budget 6 --candidate-count 12 \
  --output reports/materials-scientist-my-run

vendor/IsaacLab/.venv/bin/python scripts/audit_adaptive_materials.py \
  reports/materials-scientist-my-run/campaign
vendor/IsaacLab/.venv/bin/python scripts/audit_materials_scientist.py \
  reports/materials-scientist-my-run
```

This owns the cached Qwen3-4B-Instruct-2507 NF4 checkpoint and physical worker under
one inherited GPU lease. A parent-death watcher interrupts an orphaned worker.
No hosted provider is contacted. An explicit external endpoint is also supported
by `run_adaptive_materials.py --acquisition model`; its checkpoint identity is
operator-declared, not locally verified.

The [physical model campaign](../reports/materials-scientist-physical-001/scientist-audit.json)
completed all six selected specimens and passed the physical audit (42 checks)
and model-choice audit (54 checks). It found the twelve-candidate catalog optimum;
reference analysis recommended candidate-09 at about 9976.5 J/kg. Twelve actual
model calls used 26,129 input and 651 output tokens. This is one small authored
catalog execution, not an acquisition comparison or a new-material discovery.

Its first explanation invented prior testing despite an empty observed-result
history; another explanation named a different candidate from the actual choice.
The observer exposes that discrepancy. Explanations remain displayed as model statements: the provenance audit
does not establish their factual correctness, good acquisition decisions or
calibrated uncertainty. Failures and suboptimal selections must remain visible.

Open the [materials scientist view](http://127.0.0.1:8788/?view=materialsSearch).
It shows actual choices, pre-choice evidence counts, budget, measured progress,
published energy versus physical weighing, real station images and bound audits.
The plotted line is best observed performance, not expected improvement or a
confidence bound. A progress file alone does not establish process liveness.

To launch the qualified local preset in the browser, open **Native lab wall →
Launch and manage physical experiments → Materials scientist**. It fixes the
qualified one-cell, six-of-twelve published-library configuration. **Inspect**
opens the materials view; **Stop** targets only the verified owned coordinator,
which stops its model and physical worker. A browser launch/restart/active-stop
check passed; that intentionally interrupted job is separate from the completed
campaign above. Terminal scientific qualification runs both independent auditors.

Audit a completed physical campaign with the pinned runtime:

```bash
vendor/IsaacLab/.venv/bin/python scripts/audit_adaptive_materials.py \
  reports/adaptive-materials-physics-pilot-001
```
