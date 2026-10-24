# Complete short-cycle CPU qualification — proposal, not executed

The objective is to find whether the improved local solve can produce a
trustworthy **whole bounded elastic cycle**, rather than merely smaller
iteration updates. The current135results do not qualify a material provider.
No application source or SDK execution is added by this report.

## Fixed specimen, method and independent conditions

Use one fresh, initially resting216-node/625-tet solid,35×30×40mm, source8g
nodal mass allocation,50kPa Young's modulus,.3Poisson ratio and.2metric damping.
Keep1e6N/m contact,.001contact damping,.05friction,zero gravity,kinematic flat
platens,512contact capacity and no self-contact/springs/membrane/bending.
Retain actual SDK masses/inverses/flags,rest inverses,topology/materials and
body/contact properties. No fixed nodes or mass rewrite is allowed.

Fix factor **.25** before execution. This is a new numerical method and a new
declared physical trajectory; neither inherits qualification from107. The
factor1control has already established exact local132parity, but this new
whole-cycle design contains no factor1comparison and cannot establish a causal
whole-protocol improvement relative to it.

| Substeps per1/60s | Timestep | Original iterations/step | Actual steps |
|---|---:|---:|---:|
| 64 | 1/3840s | 96 | 360 |
| 64 | 1/3840s | 192 | 360 |
| 128 | 1/7680s | 96 | 720 |
| 128 | 1/7680s | 192 | 720 |

This full2×2matrix separates time and iteration effects. The **maximum is
2,160SDK invocations and311,040original particle iterations**, across four
isolated CPU workers. All four cases and failures are retained. No post-hoc
factor,protocol-duration,iteration or acceptance retuning is permitted.

## Physical trajectory and scope

The complete cycle lasts **90/960s=.09375s**. Each moving segment follows the
quintic `10s³−15s⁴+6s⁵`, with zero endpoint velocity and acceleration. The lower
platen remains fixed. Both numeric profiles hit every boundary exactly.

| Phase | Duration | Action |
|---|---:|---|
| Initial hold | 2/960s | Rest,upper clearance50µm |
| Approach | 8/960s | Move to the geometric first-contact seat |
| Load | 16/960s | Compress by the declared8%height target |
| Hold | 24/960s | Maintain target |
| Return | 16/960s | Return to initial50µm clearance |
| Settle | 24/960s | Retain unloaded dynamics and recovery |

Proposed endpoint convention for review: use stroke`.08×actual rest height`
(3.2mm) from the geometric seat, then independently report achieved nodal
height/strain. This explicitly fixes the legacy radius-inclusive convention
`.08×(height+2radius)` (3.248mm); it is a new declared controller trajectory,
not an unchanged replay. Material/contact and acceptance limits remain fixed.

This is an **accelerated synthetic numerical diagnostic**, not a reproduced
quasi-static BEAR protocol or empirical rate validation. The bar's approximate
elastic wave-transit time is2.47ms; the smooth16.67msload spans about6.8transits
and the25mshold about10. This motivates a short first qualification attempt but
does not establish equilibrium. If the actual hold does not settle, the case
fails; the duration is not silently extended.

No warmup,approach,preload,contact or return work is discarded. Start from actual
rest/zero velocities with initial elastic/contact reference recorded, not from
the107checkpoint. JIT compilation must add **zero** physical steps.

## Acquisition and assessment

Retain every actual step: q/qd,actual body poses/velocities,consumed pre-finalize
rigid history,public and corrected-private wrenches,untruncated contacts and
per-contact coefficients,clock,iteration counts,method invariants and raw
energies. Independent CPU reconstruction must calculate normal/damping/friction
forces and torques from the retained arrays, rather than trusting producer
summary flags. Preserve raw arrays before assertions and fail closed on missing
or nonfinite data,unexpected contact form,overflow,source drift or invalid
ownership. The original SDK iteration and deliberate relaxation stage remain
separate in the evidence.

Measure the **last half of the hold**,times38/960 through50/960s, declared before
running. Use a common960Hzgrid for cross-profile mean energy/reaction/work;
use **every actual substep** for maximum force imbalance and minimum volume
ratio. The old60Hzsparse window would be empty in this shorter cycle and is
therefore not reused or allowed to pass vacuously.

Retain the existing numerical limits:

- Positive measured hold energy and correct mass/geometry identity.
- Loading external work / mean hold elastic energy strictly between**.8and1.2**.
- Mean vector imbalance and maximum axial upper/lower force imbalance at most
  **5%**, with the same upper-reaction normalization.
- Minimum deformation determinant over every step greater than**.1**.
- Hold energy,reaction and work changes below**2%** for time refinement at each
  iteration count and iteration refinement at each timestep. Each pair changes
  only one numerical parameter.

No numerical qualification is emitted unless **all four** conditions and the
independent source/raw/ownership assessments pass. Preserve fixed-state residual
and contact-flip histories as additional diagnostics; do not equate smoothness
with convergence or hide remaining stationarity error behind force averages.

Also reconstruct the whole-cycle ledger: boundary work,elastic change,kinetic
change,instantaneous contact storage,return work and endpoint-law material/
friction/damping work. Call the remaining difference **unaccounted**,not measured
heat. Report left/right/trapezoid work sensitivity. The unchanged loading gate
and refinement checks are necessary; a closed energy-law claim needs its own
justified accounting and is not automatically inherited.

## CPU work and delivery boundary

The135warmed-step artifact interval was about.20s with96iterations and nine
observation/dump stages. Conservatively scaling by iteration count gives about
648s for2,160steps,plus about85s cold-module overhead: **plan12–15min**,not a
promised throughput. Streaming per-step raw data with only scheduled full
iteration observers may be faster; actual timings must be reported.

Use cooperative elapsed-budget checks only between SDK calls,proposed600s per
worker and1,800s across the matrix. Exceeding a budget yields an incomplete
result with retained state; it never triggers a signal,forced kill or retry.
The exact SDK-call/iteration ceilings are the primary bound. Explicit user/
parent interruption or exception cleanup stops and invalidates the attempt.

After source implementation,independent review and a fresh complete software
gate, use an ordinary owned CPU process with the isolated GCC interpreter and
explicit native-package bootstrap,CUDA hidden. No GPU lease or queued job is
changed. Proposed owner141remains unadmitted.

If this passes, the defensible claim is a **CPU-qualified bounded short elastic
cycle**. Native GPU acquisition,CUDA reproduction,architected candidates,
empirical materials,full original107protocol and room-provider integration
remain separate gates. The useful next integration is one exact qualified
scientific action in the actual furnished room,not additional geometry.
