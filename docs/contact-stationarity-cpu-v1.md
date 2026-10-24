# Bounded CPU contact-coupling diagnostic

This diagnostic adds observations to a new Newton CPU fixture. It does not
change any queued experiment, existing SDK, force limit or acceptance gate.
The maximum is **four actual physical steps**: two isolated processes run one
held-pose priming step and one driven first-contact step each. The two modes use
the legacy input update and the documented public `BODY_Q` notification.

The exact checkpoint is frozen107 original-linear /64substeps /96iterations,
world0, poststep row1689. Row1690 is the first upper contact above0.01N. The
complete source arrays, batch and independent112 raw-integrity receipt are
copied and hashed. Both baseline file hashes must match the exact112 reviewed
raw-artifact hashes, and the batch must bind the identical array hash. Newly
hashing altered checkpoint data is refused. The rebuilt fixture retains the exact216-node/625-tet rest
mesh, source-assigned nodal masses,50kPa material, damping0.2,1e6N/m contact,
0.001 contact damping,0.05 friction and original timestep. Actual SDK masses,
inverse masses, flags, materials, rest inverses and contact inputs are recorded.

This is **not exact continuation of107**: a new solver has no restored internal
warmstarts, and the held-pose priming step causes a retained, measured nodal
drift. No state is silently restored after priming. The notification can alter
the effective integration history as well as the readout. Only same-state
observer-channel comparisons isolate readout differences.

At iterations0,1,3,7,15,31,47,63,95 the subclass calls the original particle
iteration once, then retains its measured before/after update and actual
consumed rigid poses/history, contact membership and coefficients. Additional
kernels use the installed SDK contact and tetrahedral material functions on
private observation outputs. A guard verifies solver state/history/force/
Hessian/displacement/penalty buffers are unchanged by these observers.

The reported residual is a **simultaneous frozen-state diagnostic** combining
the actual inertial target with SDK material and contact forces. The native
color sweep evaluates different positions sequentially; its original staggered
contact buffer is retained separately. The observer residual is not falsely
labelled that kernel's color-time RHS. A block-Newton update is computed only
for diagnosis and is never applied.

Contact capacity is512. Overflow, edge/face contact, unexpected pinned nodes,
membrane/bending/spring terms or nonfinite arrays cause refusal. A240s worker
budget is checked cooperatively **between SDK steps** and never sends a signal,
terminates a worker or triggers a restart. The existing owned-process wrapper
still forwards explicit user/parent interruption and performs exception cleanup;
any interruption, termination, forced cleanup or nonclean receipt invalidates
the diagnostic, stops the sequence and is retained without retry.

Use the separately built GCC CPython with the new explicit native-sitepackages
bootstrap, hidden CUDA and disabled user site. The old interpreter is not
declared repaired. Actual resolved package paths, versions, Python build,
loaded extension/library hashes, owned import closure and SDK source copies
are retained with the output. The diagnostic cannot qualify GPU force
acquisition, an elastic protocol, empirical material fidelity or a full room.
