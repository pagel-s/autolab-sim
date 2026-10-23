# Independent raw contact-protocol assessment

`labenv/contact_protocol_assessment_v1.py` reopens the exact retained initial and
every-substep NPZ acquisitions from the four-protocol, two-resolution diagnostic.
It never calls the producer's `account_world` or `elastic_series` functions.

The API is `assess_contact_probe(root, probe, *, owner_record=None)`. Its return is
deterministic. A retained review can wrap it under `assessment`; timestamps belong
outside that object. `raw_artifact_sha256` uses repository-relative paths and binds
originals, retained copies, sources, SDK implementation files, worker receipts and
raw observations. An explicit outer `owner_record` is required before any protocol
could be eligible. No recorded receipt is presented as a live process observation.

Independent checks cover the complete 216-node/625-tetrahedron parity mesh in each
world, positive lumped masses and total loaded mass, initial rest/velocity/contact
reference, world and platen assignment, the actual declared actuator trajectory,
BDF1 nodal velocities, stable Neo-Hookean energy, nodal kinetic energy, trapezoidal
platen work, sparse-frame-to-substep mapping, every saved arithmetic series, actual
hold windows, unchanged numerical gates and the 32/96 versus 64/96 refinement pair.
The original-motion replay and the full runtime-only prerequisite are reopened.
These lineage checks reuse separately reviewed prerequisite/replay readers; the
new nodal and work arithmetic is independent of the acquisition implementation.

`status: passed` and `raw_integrity_verified: true` describe a complete verified
raw assessment. They can accompany rejected numerical results. The field
`numerically_accepted_protocol_ids_from_attributed_forces` records the numerical
test on the acquired force signals; it does not override acquisition limitations.

Frozen diagnostic107 passes `solver.body_q_prev` to soft-contact force harvesting
after `SolverVBD.step`. In the pinned Newton1.5.2 implementation, rigid finalization
has already advanced that history. The SDK's force collection documentation
requires a snapshot before the step. Thus damping/friction force acquisition and
its derived work are not qualified: `force_history_acquisition_qualified` is false,
and `qualified_protocol_ids` stays empty. This is not established as the cause of
the observed energy discrepancy. A fresh versioned acquisition and assessment are
required. Existing sources and results remain unchanged.

Contact potential, count and penetration are attributed GPU aggregates. This
review does not independently reconstruct individual contact records. The energy
residual includes unmeasured algorithmic/damping/contact-history effects and is
never labeled measured physical dissipation. No empirical material, fracture,
plasticity, complete laboratory, general safety or trained-policy claim follows.

Read-only CPU review, after the exact diagnostic owner terminates:

```bash
vendor/IsaacLab/.venv/bin/python scripts/review_native_contact_protocols_v1.py \
  --probe reports/native-contact-protocol-probe-001 \
  --owner-record reports/development-owned-qualification-107/launch.json \
  --output reports/native-contact-protocol-independent-review-001
```

The tests use explicitly synthetic, nonresponsive CPU fixtures. They test refusal
and evidence integrity; they are not native simulated experiments or calibration.
