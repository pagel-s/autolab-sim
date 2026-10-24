# Actual synthetic XRD acquisition validation

The once-approved run passed **16/16 tests**, all6 environment/numeric acceptance checks and19 terminal source/generation checks. All four fixed development cases and both scripted reference policies are retained, without threshold changes or retries.

| Case | True fraction (evaluator only) | Nominal report | Reference + fresh broad report |
|---|---:|---:|---:|
| 0 | 0.350 | 0.346537 | 0.348773 |
| 1 | 0.350 | 0.062988 | 0.351698 |
| 2 | 0.700 | 0.724281 | 0.698715 |
| 3 | 0.200 | 0.028914 | 0.199221 |

At the predeclared0.03 absolute-fraction tolerance,2/4 nominal results were accepted while scientifically wrong;4/4 reference-plus-broad-reacquisition reports were accurate. This is a **joint diagnostic/reacquisition intervention**: the run does not isolate reference calibration from broader data/additional counts. It does not show that this route is optimal or necessary. The nominal route cost467 synthetic time ticks/1scan; the longer route7267ticks/3scans. Extra evidence is not free.

The environment actually executes typed acquisitions, distinct conditional-Poisson scans, explicit scan/time/decision budgets, public-array-only fitting, cache/refusal semantics, numeric final reports and abstention. The separate evaluator reconstructs source counts and costs and compares the final number with private construction truth. Public traces do not contain that truth, latent means or actual nuisance settings. Source/input copies and their original aliases are retained under `frozen/`.

**Limits:** scripted reference policies, synthetic TiO2/idealized cost/noise/atomic model, four predeclared development cases. No LLM, future held-out agent generalization, interval-coverage certificate, experimental phase truth/calibration, PG/AIF mapping, synthesis discovery, GPU/full-room qualification or application promotion is claimed. Point/parameter-recovery tests check numerical correctness under the matched model; confidence intervals remain null/unqualified.

Actual public traces are in `validation/case-000` through `case-003`; each has separate evaluator-only records and full attempted-command receipts. `validation/qualification.json`, `terminal-closure.json` and `outcome.json` bind the actual results and process lifetime.
