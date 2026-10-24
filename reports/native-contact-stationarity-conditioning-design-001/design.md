# Bounded local solve-conditioning comparison — design only

This is a proposed **numerical-method diagnostic**, not a material retuning,
acceptance change, qualified protocol or GPU run. No new physics has run.
`assessment.json` binds the actual132 arrays and SDK sources used below.

## Why it is worth testing

The corrected-public and legacy modes in132 have bit-identical local node
trajectories, while the large iteration oscillation remains. Actual contact
records switch active/inactive repeatedly, and measured iteration updates do
not shrink by96iterations. The actual normal penalty block1e6N/m is orders of
magnitude larger than local material/inertial blocks. The float32 spacing near
the upper surface is3.725nm. A frozen-node scalar balance can require less
penetration than the first representable positive force increment. Thus a
globalized/underrelaxed update is a sensible bounded hypothesis to test.
Neither the history defect nor the full work/energy discrepancy is declared
causally resolved.

## Predeclared matrix

- Three **isolated CPU workers**, explicit native bootstrap in the separately
  built GCC interpreter, CUDA hidden.
- Public input notification and correct same-history wrench acquisition in all
  cases. Factors **1,.5,.25**, fixed before seeing outcomes.
- Each starts from the exact same frozen107 row1689 input. One held-pose priming
  step followed by the same row1690 first-contact drive: **six actual steps
  maximum across the matrix**. Every priming drift remains visible; no state is
  reset between the two steps. Any different priming result is part of the
  changed method, not concealed.
- Same216nodes/625tets, actual mass/inverse/flags/material readbacks,
  50kPa/.3 material,damping.2,1e6N/m contact,.001contactdamping,.05friction,
  1/(60×64)s timestep and96iterations. No additional physical steps or altered
  material/contact/acceptance limits.
- Cooperative elapsed budget only between steps. Explicit interruption or
  exception cleanup fails the attempt; no timeout kill/restart or automatic
  pass-seeking retry.

## Safe implementation boundary

Use a NEW solver subclass and NEW kernels; do not modify the installed SDK or
any admitted producer. Before each original particle iteration, capture actual
positionQ0 and cumulative displacementD0. Call the original method once and
retain its unrelaxedQ1/D1 and native staggered contact buffer.

For factor1, do **nothing** to the original result. That preserves a literal
reference control rather than a purported equivalent recomputation.

For factors below1, set
`Drelaxed = D0 + alpha*(D1-D0)` and rebuild position from the **actual**
`pos_prev_collision_detection + Drelaxed`, using the same arithmetic/invariant
as the original no-self-contact truncation path. Copy the resulting input
position to `state_out.particle_q` as the original method does. Relaxing onlyQ
while leavingD1 unchanged would corrupt the next iteration; that is prohibited.
No force/Hessian, material, history or acceptance buffer is overwritten.

Retain Q0/D0,Q1/D1,relaxedQ/D,baseposition,actual alpha, all consumed contact
inputs, and all rigid histories. Compute the same private frozen-state
observers **after relaxation**, without changing any solver buffer. Store raw
states before all assertions, including failure cases.

## Assessment before any broader claim

Factor1 must reproduce132 public-notify positions, actual updates and wrenches
within exact bit parity, or the reference-control comparison is refused.
Verify the cumulative-displacement/position invariant from actual readbacks
for all factors. Verify exactly2calls/worker,96iterations/call,512untruncated
vertex contacts, actual parameters, and no observer writes.

Report all nine selected iterations for every case, including maximum update,
active-set switches,z-residualRMS and maximum residual, raw contact force,
normal/material/inertial block conditioning and priming drift. Predeclare
descriptive comparison at iteration95 and over the last recorded iterations;
do not invent a passing material threshold from these local results. A smaller
endpoint residual is useful engineering evidence; it does **not** establish
full-protocol work/energy closure, physical fidelity or general convergence.

If the bounded change helps, the next experiment is a separately declared full
protocol with temporal refinement and independent energy/contact validation.
If it fails, retain the result; consider a documented line search or a distinct
candidate/contact system only as a newly declared scope. The queued113 probe
and its original acceptance gates remain untouched.
