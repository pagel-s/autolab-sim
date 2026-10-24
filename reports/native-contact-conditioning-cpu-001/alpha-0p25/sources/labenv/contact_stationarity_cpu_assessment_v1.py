"""Pure arithmetic for a local, actual CPU solver diagnostic; no physics gate.

No Newton/Warp import occurs here. A frozen-state residual can distinguish large
remaining force imbalance from a small measured iteration update, but is not a
reconstruction of the color-time RHS or a qualification of any force channel.
"""
import math
import numpy as np

ITERATIONS = (0, 1, 3, 7, 15, 31, 47, 63, 95)
CHECKPOINT_INDEX = 1689
TARGET_INDEX = 1690
DT = 1.0 / (60 * 64)


def require(value, message):
    if not value:
        raise ValueError(message)


def verify_checkpoint_binding(review, batch, observed_sha256, baseline_relative, expected_npz_path):
    """A previously reviewed checkpoint cannot be replaced by newly hashed data."""
    require(review.get('status') == 'passed' and review.get('raw_integrity_verified') is True
            and review.get('qualified_protocol_ids') == []
            and review.get('force_history_acquisition_qualified') is False,
            'Frozen112 raw-integrity receipt with unqualified-force scope required')
    known = review.get('raw_artifact_sha256', {})
    for filename in ('batch.json', 'substep-states.npz'):
        name = baseline_relative + '/' + filename
        value = observed_sha256.get(name)
        require(isinstance(value, str) and len(value) == 64
                and all(c in '0123456789abcdef' for c in value)
                and known.get(name) == value,
                'Checkpoint bytes do not match the actual112 reviewed raw artifact: ' + filename)
    artifact = batch.get('substep_state_artifact', {})
    require(artifact.get('sha256') == observed_sha256[baseline_relative + '/substep-states.npz']
            and artifact.get('path') == expected_npz_path
            and artifact.get('steps') == 7680 and artifact.get('extra_physics_steps') == 0,
            'Source batch does not bind the exact reviewed checkpoint array bytes')
    return True


def clean_owned_exit(record):
    """Explicit interruptions invalidate capture even if a child returns zero."""
    return (record.get('status') == 'exited' and record.get('returncode') == 0
            and record.get('stopped') is True and not record.get('interruption_signal')
            and not record.get('forced_kill') and not record.get('termination_signal'))


def bounded_contacts(count, indices, shapes, capacity=512):
    require(type(count) is int and 0 <= count <= capacity,
            'Exact integer contact count within untruncated capacity required')
    corners, shape = np.asarray(indices), np.asarray(shapes)
    require(corners.shape == (count, 3) and corners.dtype.kind in 'iu'
            and shape.shape == (count,) and shape.dtype.kind in 'iu',
            'Exact contact slices required')
    require(np.all((corners[:, 0] >= 0) & (corners[:, 0] < 216))
            and np.all(corners[:, 1:] == -1) and np.all((shape >= 0) & (shape < 2)),
            'Diagnostic requires known one-world vertex/platen contact records')


def select_checkpoint(arrays):
    """Select the declared exact input rows, refusing a moved contact boundary."""
    q = np.asarray(arrays['node_q_m'])
    force = np.asarray(arrays['body_f'])
    require(q.ndim == 3 and q.shape[1:] == (432, 3)
            and len(q) > TARGET_INDEX and force.shape == (len(q), 4, 6),
            'The actual frozen two-world107 source is required')
    first = np.flatnonzero(force[:, 1, 2] > .01)
    require(len(first) > 0 and int(first[0]) == TARGET_INDEX
            and force[CHECKPOINT_INDEX, 1, 2] == 0,
            'Exact first-contact/checkpoint lineage changed')
    return dict(checkpoint_index=CHECKPOINT_INDEX, target_index=TARGET_INDEX,
                drive_time_s=CHECKPOINT_INDEX * DT,
                checkpoint_acquisition_time_s=(CHECKPOINT_INDEX + 1) * DT,
                target_drive_time_s=TARGET_INDEX * DT,
                source_upper_force_N=float(force[TARGET_INDEX, 1, 2]))


def observation_metrics(raw, *, dt=DT):
    require(type(dt) in (int, float) and math.isfinite(dt) and dt > 0,
            'Finite positive timestep required')
    vector_names = ('q_before_m', 'q_after_m', 'inertia_m', 'elastic_N',
                    'damped_elastic_N', 'contact_N')
    vectors = {name: np.asarray(raw[name], dtype=float) for name in vector_names}
    require(all(x.shape == (216, 3) and np.isfinite(x).all() for x in vectors.values()),
            'All actual observation vectors must be finite216x3 arrays')
    mass, inverse, flags = [np.asarray(raw[name]) for name in
                            ('mass_kg', 'inverse_mass_kg_inv', 'flags')]
    require(mass.shape == inverse.shape == flags.shape == (216,)
            and flags.dtype.kind in 'iu' and np.isfinite(mass).all()
            and np.isfinite(inverse).all() and np.all(mass > 0)
            and np.allclose(inverse, 1.0 / mass, rtol=2e-6, atol=0),
            'Actual mass/inverse-mass readbacks must agree')
    require(np.all((flags & 1) == 1), 'All diagnostic nodes must actually be ACTIVE')
    inertia = mass[:, None] * (vectors['inertia_m'] - vectors['q_after_m']) / (dt * dt)
    damping = vectors['damped_elastic_N'] - vectors['elastic_N']
    residual = inertia + vectors['damped_elastic_N'] + vectors['contact_N']
    delta = vectors['q_after_m'] - vectors['q_before_m']
    result = dict(
        maximum_actual_iteration_update_m=float(np.linalg.norm(delta, axis=1).max()),
        iteration_update_l2_m=float(np.linalg.norm(delta)),
        fixed_state_z_residual_RMS_N=float(np.sqrt(np.mean(residual[:, 2] ** 2))),
        fixed_state_maximum_residual_N=float(np.linalg.norm(residual, axis=1).max()),
        fixed_state_residual_l2_N=float(np.linalg.norm(residual)),
        fixed_state_z_residual_sum_N=float(residual[:, 2].sum()),
        fixed_state_contact_z_sum_N=float(vectors['contact_N'][:, 2].sum()),
        fixed_state_elastic_z_sum_N=float(vectors['elastic_N'][:, 2].sum()),
        fixed_state_damping_z_sum_N=float(damping[:, 2].sum()),
        fixed_state_inertia_z_sum_N=float(inertia[:, 2].sum()),
        residual_is_native_color_time_rhs=False,
        force_or_protocol_qualified=False,
    )
    hessians = [np.asarray(raw[name], dtype=float) for name in
                ('damped_hessian_N_m', 'contact_hessian_N_m')]
    require(all(h.shape == (216, 3, 3) and np.isfinite(h).all() for h in hessians),
            'Finite actual observer Hessians required')
    H = hessians[0] + hessians[1] + mass[:, None, None] / (dt * dt) * np.eye(3)
    eigenvalues = np.linalg.eigvalsh(.5 * (H + H.swapaxes(1, 2)))
    require(np.all(eigenvalues > 0), 'Diagnostic Hessians must remain positive definite')
    hypothetical_update = np.linalg.solve(H, residual[..., None])[..., 0]
    result.update(
        fixed_state_block_Newton_update_max_m=float(np.linalg.norm(hypothetical_update, axis=1).max()),
        minimum_fixed_state_block_eigenvalue_N_m=float(eigenvalues.min()),
        maximum_fixed_state_block_condition=float((eigenvalues[:, -1] / eigenvalues[:, 0]).max()),
        hypothetical_update_applied=False,
    )
    return result, dict(inertia_N=inertia, material_damping_N=damping,
                        fixed_state_residual_N=residual, measured_iteration_update_m=delta,
                        unapplied_fixed_state_block_Newton_update_m=hypothetical_update)
