"""Pure observer-contract tests; these do not import or execute a simulator."""
import hashlib
import io
import unittest
import numpy as np

from labenv.contact_stationarity_cpu_assessment_v1 import (
    CHECKPOINT_INDEX, TARGET_INDEX, DT,
    bounded_contacts, clean_owned_exit, observation_metrics, select_checkpoint,
    verify_checkpoint_binding,
)


def fixture():
    result = {name: np.zeros((216, 3), dtype=np.float64) for name in (
        'q_before_m', 'q_after_m', 'inertia_m', 'elastic_N', 'damped_elastic_N', 'contact_N')}
    result.update(mass_kg=np.full(216, .008 / 216),
                  inverse_mass_kg_inv=np.full(216, 216 / .008),
                  flags=np.ones(216, dtype=np.int32),
                  damped_hessian_N_m=np.zeros((216, 3, 3)),
                  contact_hessian_N_m=np.zeros((216, 3, 3)))
    return result


class ContactStationarityCPUContractTests(unittest.TestCase):
    def test_exact_reviewed_raw_hashes_refuse_changed_array_with_same_contact_shape(self):
        base = 'reports/declared-baseline'
        n = TARGET_INDEX + 2
        original = dict(node_q_m=np.zeros((n, 432, 3), dtype=np.float32),
                        body_f=np.zeros((n, 4, 6), dtype=np.float32))
        original['body_f'][TARGET_INDEX:, 1, 2] = 11.8518
        def digest_arrays(arrays):
            stream = io.BytesIO(); np.savez_compressed(stream, **arrays)
            return hashlib.sha256(stream.getvalue()).hexdigest()
        original_digest = digest_arrays(original)
        pins = {base + '/batch.json': 'a' * 64, base + '/substep-states.npz': original_digest}
        review = dict(status='passed', raw_integrity_verified=True, qualified_protocol_ids=[],
            force_history_acquisition_qualified=False, raw_artifact_sha256=dict(pins))
        batch = dict(substep_state_artifact=dict(sha256=original_digest,
            path='/exact/declared-baseline/substep-states.npz', steps=7680, extra_physics_steps=0))
        verify_checkpoint_binding(review, batch, pins, base, batch['substep_state_artifact']['path'])
        # An array can retain the same dimensions and first-contact boundary
        # while changing an unrelated node value. Its new content hash is refused.
        changed = {key: value.copy() for key, value in original.items()}
        changed['node_q_m'][CHECKPOINT_INDEX, 50, 0] = 1e-6
        self.assertEqual(select_checkpoint(original), select_checkpoint(changed))
        altered = dict(pins); altered[base + '/substep-states.npz'] = digest_arrays(changed)
        with self.assertRaises(ValueError):
            verify_checkpoint_binding(review, batch, altered, base, batch['substep_state_artifact']['path'])
        changed_batch = dict(pins); changed_batch[base + '/batch.json'] = 'd' * 64
        with self.assertRaises(ValueError):
            verify_checkpoint_binding(review, batch, changed_batch, base, batch['substep_state_artifact']['path'])
        batch['substep_state_artifact']['sha256'] = 'c' * 64
        with self.assertRaises(ValueError):
            verify_checkpoint_binding(review, batch, pins, base, batch['substep_state_artifact']['path'])

    def test_zero_return_after_interruption_is_not_clean_and_never_allows_next_case(self):
        record = dict(status='exited', returncode=0, stopped=True, termination_signal=None)
        self.assertTrue(clean_owned_exit(record))
        for key, value in (('interruption_signal', 2), ('forced_kill', True),
                           ('termination_signal', 15), ('status', 'failed')):
            with self.subTest(key=key):
                self.assertFalse(clean_owned_exit({**record, key: value}))

    def test_actual_update_and_fixed_state_force_arithmetic(self):
        raw = fixture()
        raw['q_after_m'][0, 2] = 1e-6
        raw['inertia_m'][0, 2] = 2e-6
        raw['elastic_N'][0, 2] = -.4
        raw['damped_elastic_N'][0, 2] = -.5
        raw['contact_N'][0, 2] = .3
        before = {key: value.copy() for key, value in raw.items()}
        metrics, derived = observation_metrics(raw)
        inertial_force = raw['mass_kg'][0] * 1e-6 / DT ** 2
        self.assertAlmostEqual(derived['fixed_state_residual_N'][0, 2], inertial_force - .2)
        self.assertAlmostEqual(derived['material_damping_N'][0, 2], -.1)
        self.assertAlmostEqual(metrics['maximum_actual_iteration_update_m'], 1e-6)
        self.assertFalse(metrics['hypothetical_update_applied'])
        self.assertFalse(metrics['force_or_protocol_qualified'])
        self.assertTrue(all(np.array_equal(value, raw[key]) for key, value in before.items()))

    def test_actual_mass_inverse_flags_and_finite_checks(self):
        mutations = (
            ('inverse_mass_kg_inv', 0.), ('mass_kg', 0.), ('flags', 0),
            ('contact_N', np.nan), ('contact_hessian_N_m', np.inf))
        for key, value in mutations:
            with self.subTest(key=key):
                raw = fixture(); raw[key].flat[0] = value
                with self.assertRaises(ValueError):
                    observation_metrics(raw)

    def test_negative_fixed_state_hessian_refused(self):
        raw = fixture()
        raw['contact_hessian_N_m'][0] = np.eye(3) * -1e10
        with self.assertRaises(ValueError):
            observation_metrics(raw)

    def test_contact_count_is_never_truncated_or_integer_coerced(self):
        for count in (True, 1., 513, -1):
            with self.subTest(count=count), self.assertRaises(ValueError):
                bounded_contacts(count, np.array([[0, -1, -1]]), np.array([0]))
        bounded_contacts(1, np.array([[215, -1, -1]]), np.array([1]))
        for indices, shapes in (([[216, -1, -1]], [0]), ([[0, 1, -1]], [0]),
                                ([[0, -1, -1]], [2]), ([[0., -1., -1.]], [0])):
            with self.assertRaises(ValueError):
                bounded_contacts(1, np.array(indices), np.array(shapes))

    def test_exact_source_first_contact_lineage(self):
        n = TARGET_INDEX + 2
        arrays = dict(node_q_m=np.broadcast_to(np.zeros((432, 3)), (n, 432, 3)),
                      body_f=np.zeros((n, 4, 6)))
        arrays['body_f'][TARGET_INDEX:, 1, 2] = 11.8518
        chosen = select_checkpoint(arrays)
        self.assertEqual(chosen['checkpoint_index'], CHECKPOINT_INDEX)
        self.assertAlmostEqual(chosen['checkpoint_acquisition_time_s'], TARGET_INDEX * DT)
        arrays['body_f'][CHECKPOINT_INDEX, 1, 2] = .1
        with self.assertRaises(ValueError):
            select_checkpoint(arrays)


if __name__ == '__main__':
    unittest.main()
