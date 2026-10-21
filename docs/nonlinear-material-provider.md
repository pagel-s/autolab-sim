# Nonlinear coupon provider

`labenv.hyperelastic_process.solve_coupons` adds batched Warp force-controlled
uniaxial incompressible neo-Hookean coupons. It uses homogeneous quasistatic
deformation with free lateral surfaces and a declared stretch range of 0.5–1.5.

For stretch λ, the nominal stress is `μ(λ − λ⁻²)` and energy per reference volume
is `μ/2 (λ² + 2/λ − 3)`. The constitutive assumption follows
[Bower, Applied Mechanics of Solids §3.5](https://solidmechanics.org/Text/Chapter3_5/Chapter3_5.php).
These are engineering parameters; no material calibration is claimed.

Verification uses independent polynomial roots, force balance, volume preservation,
numerical work integration, the small-strain limit, batch permutation and domain
rejection. [CPU qualification](../reports/hyperelastic-cpu-001/qualification.json)
passed 43 checks; [GPU qualification](../reports/hyperelastic-gpu-001/qualification.json)
also passed all 43 checks.

```bash
flock -x reports/.lab-gpu-owner.lock \
  vendor/IsaacLab-Arena/.venv/bin/python scripts/qualify_hyperelastic_process.py \
  --device cuda:0 --output reports/hyperelastic-my-run
```

The native instrument queue accepts `--process-provider hyperelastic` with
authored coupon parameters. [Four contact-loaded fixtures](../reports/native-labs-hyperelastic-001/qualification.json)
passed fresh mass acquisition and two nonlinear GPU microbatches;
the [independent coupling audit](../reports/native-labs-hyperelastic-001/coupling-audit.json)
checks the source snapshots, job results and constitutive balance. This is
fixture coupling. Reproduce the audit
with `python3 scripts/audit_native_process.py reports/native-labs-hyperelastic-001`.
The provider is not a
3-D deformable-contact solver, porous-structure model, fracture/dissipation model
or experimental validation. A later
[four-world complete native workflow](../reports/native-labs-operator-377890044d0f/qualification.json)
also passed actual robot delivery, support diagnosis/withdrawal, fresh weighing,
nonlinear jobs and archival, with a bound independent audit. Loads −100 through
−400 N produced stretches about 0.927 through 0.763. These authored coupons use
μ=400 kPa, a 35×30 mm reference area and a 40 mm length. No experimental parameter
fit or 3D compression/contact claim follows from this integration.
