# Actual CPU contact-coupling diagnostic132

The bounded run completed **four actual Newton CPU steps**, with two isolated
processes and no GPU/Kit/model/service/queue changes. Each process used the
separate GCC CPython3.12.14 plus explicitly bound native Newton1.5.2,
Warp1.16.0 and NumPy2.3.1 packages. Both workers and the outer owner exited0;
all four observed process generations were absent at the terminal host check.

The postterminal ownership/hash/arithmetic closure passed **1,874 checks**.
This is capture/provenance and arithmetic evidence, **not physics qualification**.
The source checkpoint is exactly112-reviewed107 original64/world0 row1689,
followed by authored first-contact pose1690. Actual rest topology is216nodes/
625tets, all nodal masses and inverse masses positive, all nodes ACTIVE, no
membrane/bending/spring terms, and both platens kinematic. Actual arrays and
consumed contact membership/materials/history are retained.778source files and
41runtime/build/binary files are pinned per isolated case.

The held-pose priming step moved a node by at most **10.43nm**. That drift is
retained; no state was silently restored. A fresh solver has no restored107
warmstart/history, so this remains a **local checkpoint-start diagnostic**.

## Useful result

The legacy-input and public-notify modes produced **bit-identical particle
positions for both actual steps**. In the notified case, the public wrench
exactly equals the private harvest using the saved consumed history. At the
driven step, the upper reaction is15.358620N using that history, versus
15.358379N with the post-finalize legacy history: a difference of0.0002403N.
The documented acquisition correction does not remove the large local
iteration imbalance in this fixture. This does not establish its effect on
the entire107 protocol or the cause of the original work/energy gap.

After the held step, fixed-state z-residualRMS is about1.5µN. During first
contact, the actual iteration updates remain about1.2–1.4µm through96iterations.
The simultaneous postiteration z-residualRMS is0.203N at iteration1,0.191N at63
and0.268N at95. It is **not a logged native color-time RHS**: the native color
sweep evaluates staggered positions. Its original contact-force buffer is
retained separately and differs from postiteration evaluation by about1.4N.

The raw per-node data show repeated active-contact transitions. At the final
observed iteration,13of36upper records change active→inactive and16change
inactive→active during the sweep. One node moves from an inactive surface value
back1.43µm into contact, producing approximately1.43N of penalty force.
The contact normal stiffness is1e6N/m, whereas its nodal inertial/material
normal blocks are only tens/hundreds ofN/m. At another inactive node, a single
float32 z increment3.725nm changes normal force from0 to2.387mN, while its
frozen-state noncontact balance would require about0.257mN. These are evidence
of a difficult nonsmooth/finite-precision local solve, not a complete causal
explanation or permission to accept the rejected material result.

## Next bounded diagnostic

Test an explicitly declared numerical underrelaxation of the original full
particle-iteration update at factors1,.5,.25 with the **same** contact,
material,timestep and96iterations. Preserve the internal cumulative
displacement/position relationship and all pre/post state. Factor1 must remain
a literal no-op and reproduce this run. This needs a new producer and review;
no such step has been executed here. Full protocol/refinement and independent
work/contact assessment remain necessary before any provider or room upgrade.

All force/profile/full-room/causal qualification flags remain **false**.
Closure001's report-only syntax failure is retained separately; it caused no
new simulation or rerun of132.
