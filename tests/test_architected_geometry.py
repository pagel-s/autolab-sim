import unittest
import numpy as np
from labenv.architected_geometry import build_mesh,validate_geometry
from labenv.spatial_fem import elastic_evidence


class ArchitectedGeometryTests(unittest.TestCase):
    def spec(self,kind='bcc'):
        return dict(type=kind,unit_cells=1,resolution=12,cap_layers=1,**({'relative_radius':.16} if kind=='bcc' else {'level_band':.65}))

    def test_connected_porous_mesh_and_exact_mass_moments(self):
        for kind in ['bcc','schwarz_p']:
            mesh=build_mesh([.04]*3,self.spec(kind));v=np.array(mesh['vertices_m']);t=np.array(mesh['tetrahedra'])
            self.assertEqual(mesh['boundary_nonmanifold_edges'],0)
            self.assertLess(mesh['relative_density'],.8);self.assertGreater(mesh['relative_density'],.1)
            self.assertTrue(np.all(np.linalg.eigvalsh(mesh['inertia_per_kg_m2'])>0))
            self.assertTrue(np.allclose(mesh['centroid_m'],[0,0,.02],atol=1e-10))
            zero=elastic_evidence(v,v,t,50000.,.3);self.assertAlmostEqual(zero['energy_J'],0.,places=12)
            self.assertAlmostEqual(zero['rest_volume_m3'],mesh['volume_m3'],places=14)

    def test_scaling_preserves_density_and_scales_inertia_and_volume(self):
        a=build_mesh([.025]*3,self.spec());b=build_mesh([.05]*3,self.spec())
        self.assertAlmostEqual(b['volume_m3']/a['volume_m3'],8.)
        self.assertTrue(np.allclose(np.array(b['inertia_per_kg_m2']),np.array(a['inertia_per_kg_m2'])*4))

    def test_nonmanifold_octet_is_refused_instead_of_simulated_as_valid(self):
        with self.assertRaisesRegex(ValueError,'Nonmanifold'):
            build_mesh([.035,.03,.04],dict(type='octet',unit_cells=2,resolution=16,cap_layers=1,relative_radius=.14))

    def test_ambiguous_or_underresolved_parameters_rejected(self):
        for bad in [dict(self.spec(),resolution=True),dict(self.spec(),unit_cells=3),dict(self.spec(),relative_radius=float('nan')),dict(self.spec(),hidden_result=True)]:
            with self.assertRaises(ValueError):validate_geometry(bad)
