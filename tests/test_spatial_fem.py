import unittest
import numpy as np
from labenv.spatial_fem import elastic_evidence, boundary_triangles, lame_parameters


class SpatialFemTests(unittest.TestCase):
    def setUp(self):
        self.rest=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]])
        self.tets=np.array([[0,1,2,3]])

    def test_rest_and_rigid_rotation_have_zero_energy_and_stress(self):
        for q in (self.rest,self.rest@np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])+3):
            result=elastic_evidence(self.rest,q,self.tets,1000.,.3)
            self.assertAlmostEqual(result['energy_J'],0.,places=10)
            np.testing.assert_allclose(result['mean_first_piola_pa'],np.zeros((3,3)),atol=1e-10)

    def test_stress_is_energy_derivative_at_finite_strain(self):
        f=np.array([[1.1,.15,0.],[.03,.95,.04],[0.,.02,.7]])
        result=elastic_evidence(self.rest,self.rest@f.T,self.tets,1000.,.3)
        stress=np.array(result['mean_first_piola_pa']); h=1e-6
        for i in range(3):
            for j in range(3):
                fp=f.copy(); fm=f.copy();fp[i,j]+=h;fm[i,j]-=h
                plus=elastic_evidence(self.rest,self.rest@fp.T,self.tets,1000.,.3)['energy_J']
                minus=elastic_evidence(self.rest,self.rest@fm.T,self.tets,1000.,.3)['energy_J']
                self.assertAlmostEqual((plus-minus)/(2*h)*6,stress[i,j],places=5)

    def test_small_strain_lame_response_and_modulus_scaling(self):
        eps=1e-6; f=np.diag([1.,1.,1.+eps]);mu,lam=lame_parameters(1000.,.3)
        a=elastic_evidence(self.rest,self.rest@f,self.tets,1000.,.3)
        b=elastic_evidence(self.rest,self.rest@f,self.tets,2000.,.3)
        self.assertAlmostEqual(a['mean_first_piola_pa'][2][2]/eps,2*mu+lam,places=3)
        self.assertAlmostEqual(b['energy_J'],2*a['energy_J'],places=10)

    def test_inversion_is_reported_not_clamped_away(self):
        q=self.rest.copy();q[-1,-1]=-1
        self.assertLess(elastic_evidence(self.rest,q,self.tets,1000.,.3)['min_volume_ratio'],0)

    def test_boundary_removes_shared_tetrahedron_face(self):
        faces=boundary_triangles([[0,1,2,3],[0,2,1,4]])
        self.assertEqual(len(faces),6)
        self.assertNotIn((0,1,2),[tuple(sorted(face)) for face in faces])

    def test_invalid_material_and_degenerate_mesh_rejected(self):
        for e,nu in ((0,.3),(1000.,.5),(1000.,float('nan'))):
            with self.assertRaises(ValueError):lame_parameters(e,nu)
        with self.assertRaises(ValueError):elastic_evidence(self.rest,self.rest,[[0,0,1,2]],1000.,.3)
