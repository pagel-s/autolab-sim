# Contact-energy localization from frozen107 evidence

This is a CPU-only reanalysis of all eight completed107 profiles and both worlds (16 histories). No simulation, model call, GPU job, material, controller, threshold or original evidence changed. The independently reconstructed112 report passed198 raw-integrity checks and explicitly rejected force-history qualification. Those limits still apply; no protocol or force is newly qualified.

## What the retained states establish

For the original64-substep world0 history, the final-hold elastic energy is **7.195713mJ**, while retained trapezoidal platen work is **10.051228mJ**. The unaccounted difference after instantaneous contact and kinetic storage is **2.854779mJ**.

- An independent stable Neo-Hookean energy integral and trapezoidal constitutive virtual-work integral agree within **0.158nJ** at that hold. This checks the zero-rest-energy convention and energy-gradient arithmetic; changing an arbitrary energy reference does not explain the millijoule gap.
- Geometric normal-penalty work reconstructed over the same float32 nodes and flat platen faces is **10.051224mJ**, only **4.46nJ** below the retained work. Maximum normal-force disagreement is0.000579N; instantaneous contact-potential disagreement is below0.239nJ. The geometric part already contains the gap. This does not certify missing per-contact history or identify the solver cause.
- Hold contact storage is **0.000736mJ**, hold kinetic energy is approximately **5.47e-11mJ**, and the maximum kinetic energy anywhere is **0.000403mJ**. These retained state terms are far below the gap.
- Left versus right external force-displacement quadrature spans **0.014806mJ**, only **0.519%** of the gap. That bounded endpoint-quadrature variation cannot remove a39.7% work/energy discrepancy. It does not reconstruct unknown within-substep force history.
- The source-law endpoint material-damping estimate is **0.001044mJ**, the BDF1 inertial endpoint numerical term **0.001254mJ**, and an all-node endpoint Coulomb upper-bound estimate **0.112696mJ**. These are a posteriori law diagnostics, not measured per-iteration dissipation or rigorous continuous-time bounds.
- Actual mesh height corresponds to **8.1188%** strain because the control travel includes the declared particle-radius envelope. The independent energy calculation uses the actual nodes; relabelling it8% does not account for the work gap.
- The frozen solver source configures zero gravity. As a deliberately separate counterfactual, Earth gravity acting on the measured COM displacement would change potential by **−0.127452mJ**, still much smaller than the gap and of the release sign. Gravity is not an omitted configured load here; no fresh SDK gravity readback exists in107.

## Where the difference appears

The first quarter of observed contact-to-final platen travel contributes **2.839280mJ**, or **99.457%** of this hold discrepancy. Later quarters contribute only0.0049,0.0039 and0.0058mJ. The peak upper reaction is44.852N at0.442708s, shortly after first detected contact at0.440365s.

The discrepancy is largely returned during unloading: this history ends with0.010963mJ external net work and negligible elastic/contact energy. Calling the entire hold difference physical dissipation would therefore be unsupported. Across the full matrix, all16 provider work/energy ratios remain outside the unchanged0.8–1.2 gate.

| Protocol | Substeps | World | Work/energy | Unaccounted hold mJ | External quadrature span / gap | Geometric Coulomb endpoint bound mJ |
|---|---:|---:|---:|---:|---:|---:|
| original-linear | 32 | 0 | 1.5764 | 4.1470 | 0.711% | 0.1208 |
| original-linear | 32 | 1 | 1.5693 | 4.0959 | 0.719% | 0.1259 |
| original-linear | 64 | 0 | 1.3968 | 2.8548 | 0.519% | 0.1127 |
| original-linear | 64 | 1 | 1.4026 | 2.8966 | 0.500% | 0.1222 |
| slower-linear | 32 | 0 | 1.5221 | 3.7561 | 0.401% | 0.1465 |
| slower-linear | 32 | 1 | 1.6127 | 4.4083 | 0.329% | 0.1978 |
| slower-linear | 64 | 0 | 1.3542 | 2.5479 | 0.295% | 0.1556 |
| slower-linear | 64 | 1 | 1.3718 | 2.6747 | 0.275% | 0.1659 |
| slowest-linear | 32 | 0 | 1.5136 | 3.6947 | 0.207% | 0.2508 |
| slowest-linear | 32 | 1 | 1.5667 | 4.0773 | 0.180% | 0.3174 |
| slowest-linear | 64 | 0 | 1.3552 | 2.5552 | 0.130% | 0.2515 |
| slowest-linear | 64 | 1 | 1.3617 | 2.6021 | 0.138% | 0.2500 |
| seated-smooth | 32 | 0 | 1.4816 | 3.4647 | 0.736% | 0.2228 |
| seated-smooth | 32 | 1 | 1.5154 | 3.7081 | 0.619% | 0.2128 |
| seated-smooth | 64 | 0 | 1.3381 | 2.4319 | 0.221% | 0.2032 |
| seated-smooth | 64 | 1 | 1.3785 | 2.7227 | 0.178% | 0.2284 |

## Additional discrete normal-contact work check

A separate exploratory report reconstructs the exact algebraic contact-work identity over the actual float32-transformed flat faces. Its all-node normal-contact trapezoidal work tracks the external normal work after instantaneous penalty storage. The exact positive-part contact-activation crossing residual is only0.011628mJ in the selected original64 history (0.407% of the hold gap). The identity closes to floating-point roundoff for all16 histories. Merely correcting that activation-crossing quadrature does not explain the missing energy.

The preceding exploratory version used unquantized ideal face offsets; it is retained separately. At stiffness1e6 per vertex, a nanometre-scale face-rounding difference can change aggregate force measurably. The final report preserves the actual float32 surface transformation rather than silently treating the two fields as identical.

## Engineering implications and limits

1. Finish the already admitted113 public-notify/public-harvest comparison. On fixed107 states, the geometric normal channel dominates the measured work; fixing only the old poststep damping-history readback is not evidence that the millijoule gap disappears. Public notify can also change effective solver input/history and thus the resulting state trajectory; compare those trajectories separately.
2. If corrected acquisition still rejects, prioritize a source-bound per-particle endpoint stationarity/force-work investigation during initial contact and a temporal/contact-conditioning convergence study. The retained107 arrays lack actual per-iteration contact forces, solver residuals and within-substep paths, so they cannot identify which solver/coupling update produced the discrepancy.
3. Keep a separately declared softer-contact finite-candidate domain distinct from repair of this1e6 diagnostic fixture. Do not lower numerical gates, subtract the unexplained work as a correction, or label it measured physical damping.

Artifacts: `assessment.json` contains105 passed arithmetic/source-pin checks, all16 summaries and original SHA256 bindings. Eight `*-derived.npz` files retain the independently derived time series. `reanalyse.py` and `analysis-spec.json` bind the report-only calculation. `../contact-normal-work-diagnostic-002/assessment.json` records the separate exact normal-field work identity. `../contact-energy-localization-001/` retains the initial sparse-frame mapping software error; it is not a physics failure.
