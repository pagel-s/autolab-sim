"""Adversarial V3 construction/domain tests; no SDK/model/service/process calls."""
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest

import numpy as np

from labenv import contact_short_cycle_audit_v1 as physics
from labenv import contact_short_cycle_audit_v3 as v3
from test_contact_short_cycle_audit_v1 import solid_fixture


def corrected_and_prior():
    corrected = solid_fixture()
    prior = copy.deepcopy(corrected)
    prior['particle_mass'][:] = np.float32(.013824/216)
    prior['particle_inv_mass'] = 1/prior['particle_mass']
    return corrected, prior


class ConstructionAuditV3Tests(unittest.TestCase):
    def test_immutable_physics_and_prior_operational_helpers_are_explicit(self):
        self.assertIs(v3.analyze_steps, physics.analyze_steps)
        self.assertIs(v3.audit_iterations, physics.audit_iterations)
        self.assertIs(v3.refinement_gates, physics.refinement_gates)
        root = Path(__file__).resolve().parents[1]
        for name, digest in ((v3.V1_PURE_PATH, v3.V1_PURE_SHA256),
            (v3.V2_OPERATIONAL_PATH, v3.V2_OPERATIONAL_SHA256)):
            self.assertEqual(hashlib.sha256((root/name).read_bytes()).hexdigest(), digest)

    def test_actual_element_lumped_mass_change_with_identical_geometry_is_accepted(self):
        corrected, prior = corrected_and_prior()
        result = v3.validate_corrected_construction(corrected, prior)
        self.assertAlmostEqual(result['actual_mass_kg'], .008, places=8)
        self.assertEqual(set(result['changed_actual_model_fields']), {'particle_mass', 'particle_inv_mass'})
        self.assertGreater(min(np.linalg.eigvalsh(result['lumped_inertia_kg_m2'])), 0)
        np.testing.assert_allclose(result['lumped_center_of_mass_m'], [0, 0, .0203], atol=1e-9)

    def test_correct_total_but_uniform_wrong_nodal_allocation_is_rejected(self):
        corrected, prior = corrected_and_prior()
        corrected['particle_mass'][:] = np.float32(.008/216)
        corrected['particle_inv_mass'] = 1/corrected['particle_mass']
        with self.assertRaisesRegex(ValueError, 'nodal mass allocation'):
            v3.validate_corrected_construction(corrected, prior)

    def test_original_wrong_mass_and_bad_inverse_mass_cannot_be_relabelled(self):
        corrected, prior = corrected_and_prior()
        for model in (prior, dict(corrected, particle_inv_mass=prior['particle_inv_mass'])):
            with self.assertRaisesRegex(ValueError, 'mass/inverse mass'):
                v3.validate_corrected_construction(model, prior)

    def test_valid_but_changed_solve_order_and_hidden_topology_change_are_rejected(self):
        corrected, prior = corrected_and_prior()
        # A different internally valid color numbering also changes iteration
        # order, so cannot quietly accompany the declared mass correction.
        remap = np.array([1, 0, 2, 3], dtype=corrected['particle_colors'].dtype)
        corrected['particle_colors'] = remap[corrected['particle_colors']]
        groups = [np.flatnonzero(corrected['particle_colors'] == color) for color in range(4)]
        corrected['particle_color_groups'] = np.concatenate(groups)
        corrected['particle_color_group_sizes'] = np.array([len(group) for group in groups])
        physics.model_identity(corrected)
        with self.assertRaisesRegex(ValueError, 'may change only'):
            v3.validate_corrected_construction(corrected, prior)
        corrected, prior = corrected_and_prior()
        prior['extra_original_topology'] = np.array([1, 2, 3])
        with self.assertRaisesRegex(ValueError, 'field is missing'):
            v3.validate_corrected_construction(corrected, prior)

    def test_actual_matrix_must_match_zero_step_readback_including_extra_raw_fields(self):
        corrected, _ = corrected_and_prior()
        corrected['actual_tri_indices'] = np.array([[1, 2, 3]])
        same = copy.deepcopy(corrected)
        self.assertTrue(v3.require_same_construction(same, corrected))
        same['actual_tri_indices'][0, 0] = 9
        with self.assertRaises(ValueError):
            v3.require_same_construction(same, corrected)
        same = copy.deepcopy(corrected)
        same['particle_mass'] = same['particle_mass'].astype(np.float64)
        with self.assertRaises(ValueError):
            v3.require_same_construction(same, corrected)

    def test_geometry_dtype_cannot_quietly_change_with_constructor(self):
        corrected, prior = corrected_and_prior()
        corrected['rest_positions_m'] = corrected['rest_positions_m'].astype(np.float64)
        with self.assertRaisesRegex(ValueError, 'changed dtype'):
            v3.validate_corrected_construction(corrected, prior)

    def test_zero_preload_reference_is_reconstructed_even_if_both_raw_labels_change(self):
        corrected, prior = corrected_and_prior()
        corrected['initial_penalty_reference_J'] = prior['initial_penalty_reference_J'] = np.array(.01)
        with self.assertRaisesRegex(ValueError, 'zero preload'):
            v3.validate_corrected_construction(corrected, prior)
        same = copy.deepcopy(corrected)
        same['initial_particle_qd_m_s'][0, 0] = 1e-6
        with self.assertRaises(ValueError):
            v3.require_same_construction(same, corrected)

    def test_constructor_cannot_hide_a_timestep_as_zero_step_readback(self):
        class Records:
            def json(self, path):
                return dict(schema_version='native-contact-short-cycle-construction-case-3',
                    status='completed_construction_readback_unqualified', actual_SDK_steps=1,
                    model_constructions=1)
        with self.assertRaisesRegex(ValueError, 'exactly zero'):
            v3._read_construction(Records(), Path('/capture'))

    def test_postterminal_absence_cannot_substitute_for_a_live_worker_frame(self):
        class Records:
            root = Path('/root')
            def json(self, path):
                if path == 'manifest':
                    return dict(preterminal_paths=['empty-live-proof'], postterminal_path='absent')
                return dict(processes=[])
        with self.assertRaisesRegex(ValueError, 'No genuine live-host'):
            v3._verify_host_roles(Records(), 'manifest', [dict(role='worker', pid=42, ticks=123)])

    def test_exact_failed143_inputs_are_required_and_never_relabelled(self):
        formal = dict(schema_version='native-contact-short-cycle-independent-audit-2',
            status='not_qualified', bounded_cpu_short_cycle_numerical_qualified=False,
            force_acquisition_qualified=False,
            error="ValueError('Actual mass/inverse mass is not the declared8g')", sdk_steps_performed_by_assessor=0)
        review = dict(status='not_qualified', ownership=dict(all_live_frames_bound=False,
            error='No genuine live-host observation for substeps-64-iterations-192'))
        class Records:
            def pin(self, path, digest):
                pass
            def json(self, path):
                return formal if 'cpu-v2-independent-assessment-' in path else review
        admission = dict(input_sha256=dict(v3.RETAINED143))
        self.assertTrue(v3.verify_retained143_refusal(Records(), admission))
        formal['status'] = 'qualified'
        with self.assertRaises(ValueError):
            v3.verify_retained143_refusal(Records(), admission)
        formal['status'] = 'not_qualified'
        admission['input_sha256'].pop(v3.PRIOR_MODEL)
        with self.assertRaisesRegex(ValueError, 'frozen V3 input'):
            v3.verify_retained143_refusal(Records(), admission)

    def test_old_owner143_cannot_be_substituted_for_new145(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            result = v3.assess_campaign(root/'reports/capture', root/'reports/development-owned-qualification-143/launch.json',
                root/'reports/host.json', root=root)
            self.assertEqual(result['status'], 'not_qualified')
            self.assertIn('145', result['error'])
            self.assertFalse(result['bounded_cpu_short_cycle_numerical_qualified'])


if __name__ == '__main__':
    unittest.main()
