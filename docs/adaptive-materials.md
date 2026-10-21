# Budgeted adaptive materials experiments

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
public retrieval of the checksum-pinned published curves. A separate six-trial,
twelve-candidate test campaign is running; its result is not yet qualified. Specimens are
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

Audit a completed physical campaign with the pinned runtime:

```bash
vendor/IsaacLab/.venv/bin/python scripts/audit_adaptive_materials.py \
  reports/adaptive-materials-physics-pilot-001
```
