"""Pure contracts for a declared local iteration-method comparison.

Reference diagnostic integrity is inherited only from exact retained bytes.
No reference or newly calculated metric becomes physics qualification here.
"""
import numpy as np

FACTORS = (1.0, .5, .25)
LABELS = ('alpha-1', 'alpha-0p5', 'alpha-0p25')
REFERENCE_RELATIVE = 'reports/native-contact-stationarity-cpu-001'


def require(value, message):
    if not value:
        raise ValueError(message)


def validate_factor(factor):
    require(type(factor) is float and factor in FACTORS,
            'Only the three predeclared numerical relaxation factors are allowed')
    return LABELS[FACTORS.index(factor)]


def may_run_next_predeclared_factor(record):
    """A failed condition is retained; an interruption stops the whole matrix.

    Running the next distinct, predeclared factor is not retrying a failed case.
    Overall capture still requires all three cases to complete successfully.
    """
    return (record.get('status') == 'exited' and type(record.get('returncode')) is int
            and record['returncode'] >= 0 and record.get('stopped') is True
            and not record.get('interruption_signal') and not record.get('forced_kill')
            and not record.get('termination_signal'))


def required_reference_paths():
    prefix = REFERENCE_RELATIVE + '/public_notify/'
    return {REFERENCE_RELATIVE + '/qualification.json', prefix + 'qualification.json',
            prefix + 'actual-model.npz', prefix + 'actual-step-0.npz', prefix + 'actual-step-1.npz',
            *{prefix + f'step-{step}-iteration-{iteration:03d}.npz'
              for step in (0, 1) for iteration in (0, 1, 3, 7, 15, 31, 47, 63, 95)}}


def verify_reference_binding(review, observed):
    require(review.get('schema_version') == 'native-contact-stationarity-cpu-independent-retained-review-1'
            and review.get('status') == 'passed_retained_diagnostic_evidence'
            and review.get('check_count') == len(review.get('checks', []))
            and len(review.get('checks', [])) > 0
            and all(item.get('passed') is True for item in review['checks'])
            and review.get('sdk_solver_steps_performed_by_review') == 0,
            'Exact terminal independent132 diagnostic review required')
    require(all(review.get(name) is False for name in ('force_acquisition_qualified',
        'numerical_profile_qualified', 'full_native_lab_qualified', 'causal_explanation_qualified',
        'scientific_qualification', 'physical_qualification')),
        'The132 reference has no physical/scientific qualification to inherit')
    expected = review.get('input_sha256', {})
    require(required_reference_paths().issubset(expected),
            'Reference reviewer must bind the actual public-mode steps and iteration arrays')
    for name, value in expected.items():
        require(isinstance(name, str) and not name.startswith('/') and '..' not in name.split('/')
                and isinstance(value, str) and len(value) == 64
                and all(c in '0123456789abcdef' for c in value)
                and observed.get(name) == value,
                'Reference bytes no longer match the independently reviewed132 artifact: ' + str(name))
    return True


def verify_relaxation_state(raw, factor):
    """Reconstruct the actual float32 displacement update without changing it."""
    validate_factor(factor)
    names = ('original_q_before_m', 'original_q_after_m', 'relaxed_q_m',
             'displacement_before_m', 'original_displacement_after_m',
             'relaxed_displacement_m', 'collision_reference_m', 'state_out_q_m')
    a = {name: np.asarray(raw[name]) for name in names}
    require(all(value.shape == (216, 3) and value.dtype == np.dtype('float32')
                and np.isfinite(value).all() for value in a.values()),
            'Finite actual float32 iteration-state readbacks required')
    require(np.array_equal(a['original_q_before_m'],
                           np.add(a['collision_reference_m'], a['displacement_before_m'], dtype=np.float32))
            and np.array_equal(a['original_q_after_m'],
                               np.add(a['collision_reference_m'], a['original_displacement_after_m'], dtype=np.float32)),
            'Original SDK cumulative displacement/position invariant does not hold')
    if factor == 1.0:
        require(np.array_equal(a['relaxed_q_m'], a['original_q_after_m'])
                and np.array_equal(a['relaxed_displacement_m'], a['original_displacement_after_m']),
                'Factor1 must be a literal no-op on original outputs')
    else:
        delta = np.subtract(a['original_displacement_after_m'], a['displacement_before_m'], dtype=np.float32)
        expected = np.add(a['displacement_before_m'],
                          np.multiply(np.float32(factor), delta, dtype=np.float32), dtype=np.float32)
        require(np.array_equal(a['relaxed_displacement_m'], expected),
                'Actual relaxed cumulative displacement differs from the declared float32 method')
        require(np.array_equal(a['relaxed_q_m'],
                               np.add(a['collision_reference_m'], expected, dtype=np.float32)),
                'Relaxing position without coherent cumulative displacement is refused')
    require(np.array_equal(a['relaxed_q_m'], a['state_out_q_m']),
            'Actual output particle positions must match the updated input positions')
    return dict(numerical_factor=factor, actual_displacement_position_invariant_verified=True,
                literal_no_op=factor == 1.0, method_changed=factor != 1.0,
                numerical_profile_qualified=False)


def verify_reference_parity(current, reference, names):
    for name in names:
        require(name in current and name in reference
                and np.array_equal(current[name], reference[name]),
                'Factor1 failed exact132 reference parity: ' + name)
    return True
