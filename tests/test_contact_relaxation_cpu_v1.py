"""Pure new-method contracts; no Newton/Warp import or actual physics calls."""
import unittest
import numpy as np

from labenv.contact_relaxation_cpu_assessment_v1 import (
    FACTORS, may_run_next_predeclared_factor, required_reference_paths, validate_factor,
    verify_reference_binding, verify_reference_parity, verify_relaxation_state,
)


def fixture(factor):
    reference = np.zeros((216, 3), dtype=np.float32)
    reference[:, 2] = .04
    before = np.zeros_like(reference); before[:, 2] = 2e-6
    original = before.copy(); original[:, 2] = -1e-6
    relaxed = (original.copy() if factor == 1.0 else np.add(before,
        np.multiply(np.float32(factor), np.subtract(original, before, dtype=np.float32), dtype=np.float32),
        dtype=np.float32))
    original_q = np.add(reference, original, dtype=np.float32)
    relaxed_q = original_q.copy() if factor == 1.0 else np.add(reference, relaxed, dtype=np.float32)
    return dict(original_q_before_m=np.add(reference, before, dtype=np.float32),
        original_q_after_m=original_q, relaxed_q_m=relaxed_q,
        displacement_before_m=before, original_displacement_after_m=original,
        relaxed_displacement_m=relaxed, collision_reference_m=reference,
        state_out_q_m=relaxed_q.copy())


class ContactRelaxationCPUContractTests(unittest.TestCase):
    def test_failed_condition_is_retained_but_interruption_stops_matrix(self):
        failed = dict(status='exited', returncode=1, stopped=True, termination_signal=None)
        self.assertTrue(may_run_next_predeclared_factor(failed))
        for mutation in (dict(interruption_signal=2), dict(forced_kill=True),
                         dict(termination_signal=11, returncode=-11), dict(status='failed')):
            with self.subTest(mutation=mutation):
                self.assertFalse(may_run_next_predeclared_factor({**failed, **mutation}))

    def test_all_three_declared_methods_preserve_cumulative_state(self):
        for factor in FACTORS:
            with self.subTest(factor=factor):
                raw = fixture(factor)
                originals = {name: value.copy() for name, value in raw.items()}
                result = verify_relaxation_state(raw, factor)
                self.assertEqual(result['method_changed'], factor != 1.0)
                self.assertFalse(result['numerical_profile_qualified'])
                self.assertTrue(all(np.array_equal(raw[name], value) for name, value in originals.items()))

    def test_position_only_relaxation_or_stale_output_is_refused(self):
        raw = fixture(.5)
        raw['relaxed_displacement_m'] = raw['original_displacement_after_m'].copy()
        with self.assertRaises(ValueError):
            verify_relaxation_state(raw, .5)
        raw = fixture(.25)
        raw['state_out_q_m'] = raw['original_q_after_m'].copy()
        with self.assertRaises(ValueError):
            verify_relaxation_state(raw, .25)

    def test_factor1_no_op_cannot_recompute_a_different_position(self):
        raw = fixture(1.0)
        raw['relaxed_q_m'][0, 2] = np.nextafter(raw['relaxed_q_m'][0, 2], np.float32(np.inf))
        with self.assertRaises(ValueError):
            verify_relaxation_state(raw, 1.0)

    def test_bad_original_invariant_nonfinite_and_unplanned_factor_refused(self):
        raw = fixture(.5); raw['displacement_before_m'][0, 0] = 1.
        with self.assertRaises(ValueError):
            verify_relaxation_state(raw, .5)
        raw = fixture(.5); raw['original_q_after_m'][0, 0] = np.nan
        with self.assertRaises(ValueError):
            verify_relaxation_state(raw, .5)
        for value in (True, 1, .75, float('nan'), '0.5'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_factor(value)

    def test_factor1_reference_parity_requires_actual_arrays(self):
        current = dict(positions=np.zeros((216, 3), dtype=np.float32), force=np.zeros((2, 6)))
        reference = {name: value.copy() for name, value in current.items()}
        verify_reference_parity(current, reference, reference)
        current['force'][1, 2] = .0001
        with self.assertRaises(ValueError):
            verify_reference_parity(current, reference, reference)
        with self.assertRaises(ValueError):
            verify_reference_parity({}, reference, reference)

    def test_typed132_reference_rejects_rehashed_or_missing_raw_input(self):
        pins = {name: 'a' * 64 for name in required_reference_paths()}
        review = dict(schema_version='native-contact-stationarity-cpu-independent-retained-review-1',
            status='passed_retained_diagnostic_evidence', check_count=1,
            checks=[dict(name='fixture_only', passed=True)], sdk_solver_steps_performed_by_review=0,
            input_sha256=dict(pins), force_acquisition_qualified=False,
            numerical_profile_qualified=False, full_native_lab_qualified=False,
            causal_explanation_qualified=False, scientific_qualification=False,
            physical_qualification=False)
        verify_reference_binding(review, pins)
        name = next(iter(pins)); changed = dict(pins); changed[name] = 'b' * 64
        with self.assertRaises(ValueError):
            verify_reference_binding(review, changed)
        missing = dict(review); missing['input_sha256'] = dict(pins)
        missing['input_sha256'].pop(name)
        with self.assertRaises(ValueError):
            verify_reference_binding(missing, {k: v for k, v in pins.items() if k != name})
        review['force_acquisition_qualified'] = True
        with self.assertRaises(ValueError):
            verify_reference_binding(review, pins)


if __name__ == '__main__':
    unittest.main()
