"""Raw-array reconstruction tests; fixtures are not actual SDK execution."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest
import numpy as np
from labenv.finite_specimen_contract_v1 import load_fixed_candidates

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('finite_construction_probe_tested', ROOT/'scripts/probe_native_finite_construction_v1.py')
probe = importlib.util.module_from_spec(spec); spec.loader.exec_module(probe)


def fixture(samples, declaration):
    groups = []; lo = 0
    for world, sample in enumerate(samples):
        mesh = sample['mesh']; local = np.asarray(mesh['vertices_m'])
        q = local.astype(np.float32)+np.asarray(probe.ORIGINS_M[world], dtype=np.float32)
        tets = np.asarray(mesh['tetrahedra'], dtype=np.int32)
        faces = np.asarray(mesh['surface_triangles'], dtype=np.int32)
        actual = probe.continuum(q, tets, declaration['solid_density_kg_m3'])
        mass = actual['lumped_mass_kg'].astype(np.float32)
        triangles = q[faces].astype(float)
        areas = .5*np.linalg.norm(np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0]), axis=1)
        young, poisson = declaration['young_pa'], declaration['poisson']
        material = np.asarray([young/(2*(1+poisson)), young*poisson/((1+poisson)*(1-2*poisson)), probe.DAMPING_PA_S], dtype=np.float32)
        dims = np.asarray(mesh['dimensions_m'])
        grid = np.rint((local+np.asarray([dims[0]/2, dims[1]/2, 0.]))/(dims/12)).astype(int)
        colors = grid.sum(axis=1) % 4
        groups.append(dict(particle_q_m=q, particle_qd_m_s=np.zeros_like(q), particle_mass_kg=mass,
            particle_inv_mass_per_kg=(1./mass).astype(np.float32), particle_radius_m=np.full(len(q), np.float32(probe.RADIUS_M)),
            particle_flags=np.ones(len(q), dtype=np.int32), particle_world=np.full(len(q), world, dtype=np.int32),
            tetrahedra=tets+lo, inverse_rest_matrices_per_m=actual['inverse_rest_matrices_per_m'].astype(np.float32),
            tet_materials=np.tile(material, (len(tets), 1)), tet_activations=np.zeros(len(tets), dtype=np.float32),
            surface_triangles=faces+lo, tri_materials=np.zeros((len(faces), 5), dtype=np.float32), tri_areas_m2=areas.astype(np.float32),
            edge_bending_properties=np.zeros((3*len(faces)//2, 2), dtype=np.float32), particle_colors=colors.astype(np.int32)))
        lo += len(q)
    arrays = {name: np.concatenate([row[name] for row in groups]) for name in groups[0]}
    arrays['gravity_m_s2'] = np.zeros((3, 3), dtype=np.float32)
    return arrays


class NativeFiniteConstructionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = ROOT/'reports/native-architected-candidate-declaration-001'
        cls.samples = load_fixed_candidates(folder)['samples']
        cls.declaration = json.loads((folder/'declaration.json').read_text())
        cls.arrays = fixture(cls.samples, cls.declaration)

    def test_degree_two_tetra_volume_and_nodal_inertias_are_distinct(self):
        q = np.asarray([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.], [0., 0., 1.]])
        value = probe.continuum(q, np.asarray([[0, 1, 2, 3]], dtype=int), 6.)
        expected = np.full((3, 3), .0125)+np.eye(3)*.0625
        self.assertAlmostEqual(value['mass_kg'], 1.)
        np.testing.assert_allclose(value['centroid_m'], [.25]*3)
        np.testing.assert_allclose(value['inertia_kg_m2'], expected, rtol=1e-14)
        actual = probe.nodal_moments(q, value['lumped_mass_kg'])
        np.testing.assert_allclose(actual['centroid_m'], value['centroid_m'])
        np.testing.assert_allclose(actual['inertia_kg_m2'], 5*expected, rtol=1e-14)

    def test_actual_owned_package_initializer_and_transitive_modules_are_captured(self):
        paths = probe.imported_owned_python()
        for name in ('labenv/__init__.py', 'labenv/environment.py', 'labenv/scenario.py',
                     'labenv/finite_specimen_contract_v1.py', 'labenv/architected_geometry.py', 'labenv/spatial_fem.py'):
            self.assertIn(ROOT/name, paths)

    def test_exact_fixed_mesh_array_fixture_preserves_construction_scope(self):
        value = probe.assess_arrays(self.arrays, self.samples, self.declaration)
        self.assertEqual(value['status'], 'passed')
        self.assertEqual(len(value['worlds']), 2)
        self.assertTrue(value['array_contract_verified'])
        for flag in ('dynamic_inertia_correspondence_qualified', 'force_acquisition_qualified',
                     'numerical_profile_qualified', 'full_native_lab_qualified', 'material_empirically_validated'):
            self.assertIs(value[flag], False)
        for world in value['worlds']:
            self.assertGreater(world['relative_frobenius_nodal_vs_continuum_inertia_gap'], 0.)

    def test_wrong_world_material_rest_inverse_or_surface_physics_are_detected(self):
        mutations = (
            lambda a: a['particle_world'].__setitem__(0, 1),
            lambda a: a['tet_materials'].__setitem__((0, 0), 1.),
            lambda a: a['inverse_rest_matrices_per_m'].__setitem__((0, 0, 0), 0.),
            lambda a: a['tri_materials'].__setitem__((0, 0), 100.),
            lambda a: a['edge_bending_properties'].__setitem__((0, 0), 1.),
            lambda a: a['particle_radius_m'].__setitem__(0, .003),
            lambda a: a['particle_qd_m_s'].__setitem__((0, 0), .1),
            lambda a: a['particle_colors'].__setitem__(slice(None), 0),
        )
        for mutate in mutations:
            arrays = deepcopy(self.arrays); mutate(arrays)
            with self.subTest(mutation=mutate):
                self.assertFalse(probe.assess_arrays(arrays, self.samples, self.declaration)['array_contract_verified'])

    def test_reassigned_eight_gram_mass_cannot_override_exact_volume_density(self):
        arrays = deepcopy(self.arrays)
        count = len(self.samples[0]['mesh']['vertices_m'])
        arrays['particle_mass_kg'][:count] *= .008/arrays['particle_mass_kg'][:count].sum()
        arrays['particle_inv_mass_per_kg'][:count] = 1./arrays['particle_mass_kg'][:count]
        value = probe.assess_arrays(arrays, self.samples, self.declaration)
        self.assertFalse(value['array_contract_verified'])
        facts = {row['name']: row['passed'] for row in value['checks']}
        self.assertFalse(facts['world0_actual_lumped_mass_distribution'])
        self.assertFalse(facts['world0_actual_native_mass_corresponds_to_fixed_contract'])

    def test_fractional_cross_world_topology_or_nonfinite_arrays_are_refused(self):
        for name in ('tetrahedra', 'surface_triangles', 'particle_world'):
            arrays = deepcopy(self.arrays); arrays[name] = arrays[name].astype(float)
            with self.subTest(name=name), self.assertRaises(ValueError):
                probe.assess_arrays(arrays, self.samples, self.declaration)
        arrays = deepcopy(self.arrays); arrays['tetrahedra'][0, 0] = len(self.samples[0]['mesh']['vertices_m'])
        with self.assertRaises(ValueError): probe.assess_arrays(arrays, self.samples, self.declaration)
        arrays = deepcopy(self.arrays); arrays['particle_mass_kg'][0] = np.nan
        with self.assertRaises(ValueError): probe.assess_arrays(arrays, self.samples, self.declaration)

    def test_reversed_surface_and_moved_rest_geometry_cannot_pass(self):
        arrays = deepcopy(self.arrays)
        arrays['surface_triangles'][0] = arrays['surface_triangles'][0, [0, 2, 1]]
        self.assertFalse(probe.assess_arrays(arrays, self.samples, self.declaration)['array_contract_verified'])
        arrays = deepcopy(self.arrays); arrays['particle_q_m'][0, 0] += .00001
        self.assertFalse(probe.assess_arrays(arrays, self.samples, self.declaration)['array_contract_verified'])


if __name__ == '__main__':
    unittest.main()
