# Independent corrected-contact assessment

`labenv/contact_acquisition_assessment_v1.py` assesses the complete eight-worker
corrected-acquisition matrix. Its public deterministic API is
`assess_acquisition_probe(root, probe, owner_record=...)`. The separate
`scripts/review_native_contact_acquisition_v1.py` freezes its 24 application
sources, waits for that exact declared owner, and writes `assessment.json` and a
review envelope. It does not launch simulation or inference.

The three channels are evaluated on the same states of the corrected run:
legacy private harvest, private harvest using the retained before-step history,
and upstream public coupling harvest. A second implementation expands the
penalty, damping and regularized Coulomb law from every actual active contact.
It never calls either producer reconstruction or producer accounting. Its
bounded domain is nonrotating kinematic box platens with complete vertex
contacts. Unknown indices, barycentric contacts, crossing world identities,
unsupported orientations, altered material fields and capacity overflow are
refused. Force, torque, contact potential, counts, depths, history, three work
channels and every sparse frame are compared to retained substeps.

Nodal strain energy, mass/topology, kinetic energy, initial contact reference,
trajectory, work and hold/refinement checks reuse the earlier independent
assessment's mathematics. The provider thresholds remain unchanged: work/energy
strictly between 0.8 and 1.2, positive energy, volume determinant above 0.1,
hold force imbalance at most 5%, mass agreement, and changes below 2% between
32/96 and 64/96 in energy, reaction and work. A faithful failed numerical result
is preserved.

The report deliberately has separate conclusions:

- `raw_integrity_verified`: complete raw, source, SDK, retained baseline,
  projection and declared owner evidence passed.
- `sensor_path_comparison_verified`: all independently reconstructed sensor
  comparisons passed, including nonzero engaged contacts in both worlds.
- `force_history_acquisition_qualified`: those sensor comparisons also have the
  exact terminal outer owner and its genuine before-exit process observation.
- `qualified_protocol_ids`: protocols passing every unchanged numerical gate,
  only after all raw and sensor/ownership requirements pass.

An empty protocol list is a valid outcome. Passing raw review is not proof of
numerical eligibility, empirical calibration or a complete laboratory workflow.
The whole earlier 107 diagnostic and independent 112 review remain retained
runtime evidence with their original force-history and numerical refusals.

The public before-step notify call can change effective solve history. Actual
old/new node and body trajectories are compared for every matrix member, but no
sensor-only causal claim is made across these runs. Agreement of the three
channels on one corrected run has a narrower, explicit interpretation.

The hand-authored CPU tests are software fixtures, not physical results. They
exercise a calculable penalty/damping distinction, torque/work corruption,
cross-world contacts, overflow, duplicated contacts, changed contact material,
unsupported geometry, chunk boundaries, absence of engaged contacts, and a
rehashed secondary-frame edit after the NPZ projection was otherwise valid.
