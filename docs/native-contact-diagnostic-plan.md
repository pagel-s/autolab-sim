# Proposed contact and loading-protocol diagnostic

This is a declared development diagnostic, not an accepted instrument or experiment.
The original full native workflow failed its numerical assay gate. Refinement
attempt 098 crashed; fresh isolated attempt 103 produced six rejected profiles
and a fatal 64/96 graph-capture failure. Attempt 106 changed graph grouping only:
all seven isolated workers then exited cleanly and the actual baseline replay
passed. The finest work/energy ratios remained 1.397 and 1.403; work changed
12.9% and 11.9% between the finest pair. Both original numerical limits failed.
The complete assessment is retained in
`reports/native-furnished-solid-refinement-003/qualification.json`, with exact
host process closure in `reports/native-furnished-solid-refinement-closure-003`.

Attempt 107 completed the matrix below using new versioned modules and an
ordinary GPU lease. Its frozen declaration is
`reports/native-contact-protocol-probe-001/admission.json`; its owned launcher is
`reports/development-owned-qualification-107/launch.json`. All eight owned
workers exited cleanly, original-motion replay passed, and the source/input
closure stayed intact. Every protocol still failed the unchanged numerical
gates. At 64/96, the seated protocol's work/energy ratios were 1.338 and 1.379.
`reports/native-contact-protocol-probe-001/qualification.json` preserves all
results; `reports/native-contact-protocol-closure-001` verifies the ten exact
supervisor/coordinator/worker generations exited. No protocol or full native
workflow is qualified.

Read-only inspection also established a force-history acquisition defect:
the old harvest passes a rigid-body history array after the solver has advanced
it. The independent assessment keeps force-history qualification false. This
does not establish that the defect caused the energy gap. The separately
declared public-API comparison is described in
[native-contact-acquisition-plan.md](native-contact-acquisition-plan.md).

The evidence motivating this plan is specific: in actual 16/48 traces,
99.4–99.5% of final work minus stored elastic energy had already accumulated by
0.4833 s, around first contact. Later loading increments closely tracked elastic
energy. This localizes the problem but does not establish whether the initial
excess is an inertial/dissipative transient or a contact/work-acquisition issue.
`reports/native-solid-contact-transient-001/analysis.json` binds the original
traces and calculations.

The initial controller traverses a 3 mm free gap and begins touching the specimen
while already moving. Separating approach, contact seating and testing is a
physically relevant machine-control alternative. Instron's official
[compression compliance procedure](https://www.instron.com/en/resources/literature/compliance-correction/)
configures a small pre-test preload; ZwickRoell's
[compression-test guidance](https://www.zwickroell.com/industries/materials-testing/compression-test/)
describes application-specific platen alignment and specified force, speed or
travel control. These references motivate the proposed control phases; they do
not validate this synthetic material or our numerical implementation.

The proposed fixed matrix is:

| Protocol | Approach and compression | Hold and return |
| --- | --- | --- |
| Original baseline | Original combined gap/compression linear ramp, 0.5 s | Original 0.4 s hold and 0.5 s return |
| Slower linear | Same combined trajectory, 1 s | 0.4 s hold and 1 s return |
| Slowest linear | Same combined trajectory, 2 s | 0.4 s hold and 2 s return |
| Separate smooth phases | Smooth 0.2 s free-gap approach, 0.1 s contact dwell, smooth 0.5 s compression | 0.4 s hold and smooth 0.4 s return |

Each protocol must use both actual loaded specimens at 32/96 and 64/96 numerical
resolution, with isolated owned workers. Material modulus, Poisson ratio, density,
mass, dimensions, mesh, damping, contact stiffness, friction and 8% final target
remain fixed. A protocol changes machine motion explicitly; it is not described
as an unchanged physical experiment or merely a numerical-resolution fix.

The diagnostic retains every substep from the initial state: specimen
nodal positions and velocities, platen poses and velocities, actual harvested
forces, cumulative actuator work, kinetic energy, independently recomputable
elastic energy, contact-penalty potential and contact-count/penetration/stiffness
summaries. The full raw state is hash-bound; saved display frames alone are
insufficient to diagnose the observed first-contact transient. The initial
rest-node/zero-velocity/contact-energy reference is measured and retained before
stepping. The contact potential/count summaries are actual GPU-harvested
aggregates, not independent per-contact CPU reconstructions. Their scope stays
distinct from independently recomputed nodal elasticity, kinetic energy and
trapezoidal actuator work.

All approach, seating and contact work stays in the accumulated work. Nothing is
zeroed away at the main-test boundary. Whole-cycle work, elastic/contact potential
and kinetic changes must be shown separately; an unexplained residual must remain
an unexplained residual rather than being labelled measured physical damping.

The acceptance limits remain unchanged: work/elastic energy within 0.8–1.2,
minimum deformation determinant above 0.1, hold force imbalance at most 5%, and
less than 2% finest-pair change in energy, reaction and work in both worlds. Every
failed protocol and runtime outcome remains visible. A convenient coarse pass
cannot substitute for a failed fine pair. A new full native workflow still needs
fresh physical execution, custody/reset/reward evidence and independent review.

The typed runtime prerequisite reopens all 54 raw artifacts from attempt 106 and
retains 78 source, owned-process and raw-evidence copies. It explicitly records
`numerical_profile_qualified: false` and `full_native_lab_qualified: false`.
The original-motion control calls the exact prior Warp travel function and must
reproduce both 32/96 and 64/96 actual traces. Protocols run in isolated workers;
one convenient result cannot erase any other failed protocol or runtime.
