# Bounded particle endpoint stationarity diagnosis

This report reuses frozen107's original-linear64-substep/96-iteration case, world0. It analyzes retained states from the initial rest configuration through the scored hold at1.05s. It runs no simulation, GPU kernel, model call or new native process. It changes no original input, source, numerical limit or acceptance gate.

The reported residual is **a declared-law endpoint reconstruction**, not an actual measured VBD iteration residual. The reconstructed elastic force uses the retained rest mesh and declared material parameters in float64. Contact uses the retained nodes, actualfloat32 flat-face transforms and declared normal penalty/friction law. Actual per-iteration state, contact membership, model tetrahedral rest inverses/material arrays and particle flags are absent. Those limits prevent a causal or force qualification.

## Calculation and checks

For each retained endpoint, the diagnostic computes

`r = f_normal + f_contact_damping + f_friction + f_elastic + f_metric_damping − m*(v−v_previous)/dt`.

Elastic forces are the negative analytic gradient of the stable Neo-Hookean tetrahedral energy, scattered to all four element vertices. Metric damping expands the pinned Newton formula with `Cdot=(FᵀF−F_previousᵀF_previous)/dt` and viscous stress `2*k_damp*F*Cdot`. Eighteen finite-difference checks over selected interior/surface particles, axes and peak/hold states agree with the elastic gradient to a maximum **1.312e-11N**. The reconstructed upper normal-plus-legacy-damping reaction matches the retained107 upper reaction within **1.747e-5N** over the whole interval.

Two contact-damping histories are reported separately: the known legacy poststep-history interpretation and a hypothesis using the preceding retained platen pose. This does not establish what every missing VBD iteration actually consumed. Their difference is negligible beside the observed endpoint discrepancy.

## What appears near first contact

| Drive time s | Retained upper reaction N | Particle z-residual RMS N | Largest absolute particle z-residual N |
|---:|---:|---:|---:|
| 0.439844 | 0.000000 | 0.000001220 | 0.000006012 |
| 0.440104 | 11.851836 | 0.230474823 | 1.462700205 |
| 0.442448 | 44.851971 | 0.761900253 | 4.278990359 |
| 0.449740 | 12.656402 | 0.625859080 | 8.060205525 |
| 0.479687 | 0.667060 | 0.000758962 | 0.003475087 |
| 0.504948 | 1.125271 | 0.000799151 | 0.003280882 |
| 0.700000 | 4.496659 | 0.000780958 | 0.003159572 |
| 1.050000 | 4.522736 | 0.000572593 | 0.002693805 |

At the0.442448s peak endpoint, geometric normal contact sums to **−44.814456N** across the specimen, while reconstructed BDF1 inertial force sums to **+0.004350N** in z. Internal elastic and metric-damping forces sum to zero by translation invariance. The largest particle residual is **4.278990N** at a top corner. Its reconstructed elastic z-force is only−2.362e-5N and its inertial z-force−5.742e-5N, versus−4.279020N geometric normal contact. This is a large mismatch under the declared endpoint-law interpretation.

A direct crosscheck requiring no constitutive-force calculation also reproduces the transient mismatch: the retained two platen reactions at the peak sum to44.814457N upward on the platens (44.814457N downward on the specimen), versus+0.004350N reconstructed BDF1 momentum-change rate. Raw-force/velocity values and the source-assigned mass field are retained in `raw-force-momentum-check.json`. This remains an endpoint comparison, not a reconstructed continuous-time impulse.

By1.05s the z-residual RMS has fallen to0.000573N and the largest z-residual to0.002694N. Thus the diagnostic localizes a severe transient mismatch near initial contact, rather than asserting that the whole held configuration is equally unbalanced. It is consistent with insufficiently resolved/relaxed contact or a difference between consumed and harvested force/state frames; retained endpoints alone cannot decide which.

## Work discretization matters at the particles

Through1.05s, reconstructed normal-contact work on the **particles** is5.982670mJ with current-endpoint forces,10.038860mJ with trapezoidal forces, and14.095049mJ with previous-endpoint forces. These are alternative discrete products of the same retained force and displacement endpoints, not three physical measurements. Their large spread contrasts with the much smaller0.014806mJ left/right spread in the external platen work.

The current-endpoint elastic force work is−7.203854mJ, metric-damping work−0.001044mJ, regularized tangential-friction work−0.046202mJ and inertial work+0.001254mJ. The corresponding endpoint residual-work integral is−1.269687mJ. It is **not equal to the positive2.854779mJ external-work/energy gap**, because these products use different discrete force/displacement conventions. They must not be combined or subtracted as a purported physical correction.

The wide particle force-work spread is useful evidence of unresolved contact/state correlation during the initial transient. It does not reconstruct an unknown continuous within-substep force path, and does not license replacing the provider's work with whichever convention passes its quality gate.

## Mass and constraint evidence

The retained mass field has216 positive entries, zero zero-mass entries, minimum2.666666e-6kg and sum0.00800000124kg. Every retained node moves more than1µm over the observed interval; no node remains geometrically pinned throughout it.

A provenance distinction is essential:107 stores the CPU mass vector it assigns into the SDK model. **It does not retain a separate SDK mass or inverse-mass readback.** Its source explicitly assigns `model.particle_mass.assign(masses)` and `model.particle_inv_mass.assign(1/masses)`, so the declared assignment has no zero inverse masses. Actual inverse masses and particle flags remain unobserved in this report. The inertia calculation is therefore reconstructed from the retained source-assigned mass field, not authenticated as a contemporaneous SDK-array readback.

The frozen constructor calls `add_soft_grid` without fixed-boundary flags; the pinned builder defaults all four `fix_*` flags false and particle flags ACTIVE. The source disables self contact; the associated truncation branch uses unit truncation factors and infinite maximum displacement. Surface membrane/bending stiffness defaults remain zero. This source inspection finds no declared task-level particle pinning or finite displacement clamp. It does not replace missing actual flag, constraint or per-iteration readbacks.

## Concrete next development step

Finish the admitted113 public-notify/public-harvest experiment first. Do not claim its observer correction alone closes this gap: notification can also change effective solver history and resulting states.

If it still rejects, a small **new versioned contact-coupling diagnostic** should retain actual SDK particle mass/inverse mass/flags, tetrahedral rest inverses/materials, body flags and the exact poses/history/contact records consumed at selected initial-contact iterations. Record maximum per-particle force residual and update size at the actual last color/iteration, and distinguish those staggered states from the final harvested pose.

That evidence gives a decision: a large actual residual that decreases with iterations supports a predeclared iteration/contact-conditioning refinement; a small actual residual that disagrees with the declared-law reconstruction points instead to a model-parameter, pose/history or force-projection mismatch. Increasing iteration count or changing contact stiffness without this distinction could hide the wrong problem. Any softer-contact finite-candidate configuration remains a separately declared physical system with the same scientific acceptance gates.

No force, solver convergence, material fidelity, protocol or full-room physics qualification is added. The published-source124 workflow remains a separate native handling/balance plus historical-energy domain; it must not be presented as fresh deformation validation.
