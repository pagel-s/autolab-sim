"""Adversarial ownership tests, not a constitutive or native physics validation."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from labenv.mpm_operator_audit import (
    ANNOTATION, LABEL_ATOL, RUNTIME_NAMES, SOURCE_NAMES, assess_arrays, audit_run,
    geometry_labels, matrix_ownership, partition_owner,
)


def fixture():
    labels = np.array([0, 0, 1, 1], dtype=np.int32)
    arrays = {}
    for space in ('velocity', 'strain', 'collider'):
        unit = np.full(4, 64 / 27 if space == 'velocity' else 1., dtype=np.float32)
        arrays[space + '_geometry_environment'] = labels * unit
        arrays[space + '_geometry_unit'] = unit
        arrays[space + '_environment_offsets'] = np.array([0, 2, 4])
    matrices = {}
    for name, block in [('strain', [1, 3]), ('compliance', [6, 6]), ('collider', [1, 1])]:
        arrays[name + '_offsets'] = np.arange(5)
        arrays[name + '_columns'] = np.arange(4)
        arrays[name + '_values'] = np.ones((4, *block) if block != [1, 1] else (4,))
        matrices[name] = dict(nrow=4, ncol=4, block_shape=block, storage_blocks=4, compact=True)
    arrays.update(native_particle_world=np.repeat(np.arange(2), 64),
        native_body_world=labels.copy(), native_shape_world=labels.copy(),
        native_collider_world=labels.copy(), native_collider_body=np.arange(4),
        collider_ids=np.arange(4), collider_friction=np.array([.11, .11, .22, .22]))
    jobs = [dict(id=str(i), dimensions_m=[.02] * 3, particle_pitch_m=.005) for i in range(2)]
    meta = dict(world_count=2, particle_count=128, annotation=ANNOTATION, label_absolute_tolerance=LABEL_ATOL,
        friction_markers=[.11, .22], matrices=matrices,
        spaces={s: dict(node_count=4) for s in ('velocity', 'strain', 'collider')})
    return meta, arrays, jobs


def save_fixture(folder):
    meta, arrays, jobs = fixture()
    meta.update(status='assembled_operator_snapshot', schema='mpm_operator_isolation_v2',
        runtime_sources_unchanged_during_assembly=True, solver_iterations_executed=0,
        particle_advection_executed=False, numerically_qualified=False, integrated_native_instrument=False,
        empirically_validated=False, root_cause_established=False, requested_device='cpu', device='cpu')
    np.savez_compressed(folder / 'operator-arrays.npz', **arrays)
    (folder / 'inputs.json').write_text(json.dumps(jobs))
    for key, subdir, names in [('source_sha256', 'sources', SOURCE_NAMES),
                              ('runtime_source_sha256', 'runtime-sources', RUNTIME_NAMES)]:
        meta[key] = {}
        for name in names:
            path = folder / subdir / name; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('synthetic auditor fixture: ' + name)
            meta[key][name] = hashlib.sha256(path.read_bytes()).hexdigest()
    meta['arrays_sha256'] = hashlib.sha256((folder / 'operator-arrays.npz').read_bytes()).hexdigest()
    meta['input_sha256'] = hashlib.sha256((folder / 'inputs.json').read_bytes()).hexdigest()
    (folder / 'operator.json').write_text(json.dumps(meta))
    return meta


class GeometryAnnotationTest(unittest.TestCase):
    def test_noninterpolating_coefficients_require_unit_normalization(self):
        units = np.full(6, 64 / 27, dtype=np.float32)
        expected = np.repeat(np.arange(3), 2)
        labels, report = geometry_labels(expected * units, units, 3)
        np.testing.assert_array_equal(labels, expected)
        self.assertEqual(report['maximum_label_roundoff'], 0.)

    def test_fractional_or_unknown_label_and_zero_unit_are_rejected(self):
        for coeff, unit in [([0, 1.001], [1, 1]), ([0, 2], [1, 1]),
                            ([0, -1], [1, 1]), ([0, 1], [1, 0]), ([0, np.nan], [1, 1])]:
            with self.subTest(coeff=coeff), self.assertRaises(ValueError):
                geometry_labels(coeff, unit, 2)

    def test_packed_offsets_cannot_hide_missing_world(self):
        for offsets in [[0, 0, 2], [0, 3, 2], [1, 2], [0., 1., 2.]]:
            with self.subTest(offsets=offsets), self.assertRaises(ValueError): partition_owner(offsets, 2)


class SparseOperatorTest(unittest.TestCase):
    def test_block_diagonal_is_nonvacuous_and_isolated(self):
        result = matrix_ownership([0, 1, 2], [0, 1], np.ones((2, 6, 6)), [0, 1], [0, 1])
        self.assertTrue(result['passed']); self.assertEqual(result['nonzero_rows_per_world'], [1, 1])

    def test_even_tiny_cross_world_entry_is_rejected(self):
        result = matrix_ownership([0, 2, 3], [0, 1, 1], np.array([1., 1e-20, 1.]), [0, 1], [0, 1])
        self.assertFalse(result['passed']); self.assertEqual(result['cross_world_nonzero_blocks'], 1)

    def test_explicit_stored_zero_does_not_create_coupling(self):
        result = matrix_ownership([0, 2, 3], [0, 1, 1], np.array([1., 0., 1.]), [0, 1], [0, 1])
        self.assertTrue(result['passed'])

    def test_unused_row_capacity_is_not_an_active_block(self):
        result = matrix_ownership([0, 2, 4], [0, -999, 1, -999], np.array([1., np.nan, 1., np.nan]),
                                  [0, 1], [0, 1], row_counts=[1, 1])
        self.assertTrue(result['passed']); self.assertEqual(result['active_blocks'], 2)

    def test_empty_and_unexercised_world_cannot_pass(self):
        for offsets, columns, values in [([0, 0, 0], np.array([], dtype=int), np.array([])),
                                         ([0, 1, 1], [0], np.array([1.]))]:
            self.assertFalse(matrix_ownership(offsets, columns, values, [0, 1], [0, 1])['passed'])

    def test_malformed_storage_or_active_values_are_rejected(self):
        for offsets, columns, values, counts in [([0, 1, 1], [0, 1], [1., 1.], None),
                ([0, 1, 2], [0, 2], [1., 1.], None), ([0, 1, 2], [0, 1], [1., np.nan], None),
                ([0, 1, 2], [0, 1], [1., 1.], [2, 1])]:
            with self.subTest(columns=columns), self.assertRaises(ValueError):
                matrix_ownership(offsets, columns, np.asarray(values), [0, 1], [0, 1], row_counts=counts)


class CompleteOperatorTest(unittest.TestCase):
    def test_complete_synthetic_snapshot_passes_structure_only(self):
        meta, arrays, jobs = fixture()
        self.assertTrue(assess_arrays(meta, arrays, jobs)['structural_checks_passed'])

    def test_collider_from_another_world_is_detected(self):
        meta, arrays, jobs = fixture(); arrays['collider_ids'][2] = 0
        result = assess_arrays(meta, arrays, jobs)
        self.assertFalse(result['structural_checks_passed'])
        self.assertIn('active_nodes_query_only_their_actual_geometry_world',
                      [c['name'] for c in result['checks'] if not c['passed']])

    def test_contact_marker_or_native_particle_namespace_mutation_fails(self):
        for field in ['collider_friction', 'native_particle_world', 'native_shape_world']:
            meta, arrays, jobs = fixture(); arrays[field][0] = .22 if field == 'collider_friction' else 1
            with self.subTest(field=field):
                self.assertFalse(assess_arrays(meta, arrays, jobs)['structural_checks_passed'])

    def test_invalid_collider_sentinel_is_not_silently_ignored(self):
        meta, arrays, jobs = fixture(); arrays['collider_ids'][0] = -2
        with self.assertRaises(ValueError): assess_arrays(meta, arrays, jobs)

    def test_native_block_shape_is_bound(self):
        meta, arrays, jobs = fixture(); meta['matrices']['strain']['block_shape'] = [6, 3]
        with self.assertRaises(ValueError): assess_arrays(meta, arrays, jobs)

    def test_complete_binding_cannot_promote_physics_or_root_cause(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp); meta = save_fixture(folder); result = audit_run(folder)
            self.assertEqual(result['status'], 'operator_checks_passed')
            for key in ['numerical_qualification', 'native_instrument_qualification', 'empirical_validation', 'root_cause_established']:
                self.assertIs(result[key], False)
            meta['root_cause_established'] = True; (folder / 'operator.json').write_text(json.dumps(meta))
            self.assertEqual(audit_run(folder)['status'], 'operator_checks_failed')

    def test_missing_sources_or_changed_input_or_arrays_fail_closed(self):
        for mutation in ['source', 'runtime', 'input', 'array']:
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp); meta = save_fixture(folder)
                if mutation in ('source', 'runtime'):
                    meta['source_sha256' if mutation == 'source' else 'runtime_source_sha256'] = {}
                    (folder / 'operator.json').write_text(json.dumps(meta))
                elif mutation == 'input': (folder / 'inputs.json').write_text('[]')
                else:
                    with (folder / 'operator-arrays.npz').open('ab') as stream: stream.write(b'changed')
                self.assertEqual(audit_run(folder)['status'], 'operator_checks_failed')


if __name__ == '__main__': unittest.main()
