import unittest
import numpy as np

from labenv.contact_microstate_evidence_v1 import account_world,elastic_series
from labenv.spatial_fem import elastic_evidence


class ContactMicrostateTests(unittest.TestCase):
    def fixture(self):
        rest=np.asarray([[0.,0.,0.],[.03,0.,0.],[0.,.03,0.],[0.,0.,.04]])
        tets=np.asarray([[0,1,2,3]])
        q=np.repeat(rest[None,:,:],3,axis=0);q[:,:,2]*=np.asarray([1.,.96,.92])[:,None]
        upper=np.asarray([[0.,0.,.05],[0.,0.,.048],[0.,0.,.046]])
        force=np.asarray([[0.,0.,0.],[0.,0.,2.],[0.,0.,3.]])
        return dict(rest=rest,positions=q,velocities=np.zeros_like(q),tetrahedra=tets,masses=np.ones(4)*.002,
                    young_pa=50000.,poisson=.3,upper_positions=upper,upper_forces=force,recorded_work=np.asarray([0.,.002,.007]),
                    initial_upper_z=.05,contact_potential=np.asarray([0.,1e-6,2e-6]),maximum_depth=np.zeros(3),
                    contact_count=np.asarray([0,1,1]),unsupported_count=np.zeros(3,dtype=int),
                    penalty_min=np.asarray([0.,1e6,1e6]),penalty_max=np.asarray([0.,1e6,1e6]),dt_s=.001)

    def test_all_substep_energy_matches_independent_fem(self):
        f=self.fixture();energy,jmin,jmax=elastic_series(f['rest'],f['positions'],f['tetrahedra'],f['young_pa'],f['poisson'],chunk_size=2)
        for i,p in enumerate(f['positions']):
            expected=elastic_evidence(f['rest'],p,f['tetrahedra'],f['young_pa'],f['poisson'])
            self.assertAlmostEqual(energy[i],expected['energy_J'],places=13)
            self.assertAlmostEqual(jmin[i],expected['min_volume_ratio'],places=13)
            self.assertAlmostEqual(jmax[i],expected['max_volume_ratio'],places=13)

    def test_work_is_reconstructed_without_zeroing_contact_energy(self):
        result=account_world(**self.fixture())
        self.assertTrue(result['summary']['all_substep_work_matches'])
        self.assertEqual(result['independent_external_work_J'],[0.,.0020000000000000018,.007000000000000006])
        self.assertEqual(result['contact_penalty_potential_J'],[0.,1e-6,2e-6])
        self.assertIn('not measured physical dissipation',result['summary']['residual_interpretation'])
        self.assertFalse(result['summary']['material_empirically_validated'])
        bad=self.fixture();bad['recorded_work'][1]+=.001
        self.assertFalse(account_world(**bad)['summary']['all_substep_work_matches'])

    def test_finite_shape_and_mass_fail_closed(self):
        for key,mutate in [('velocities',lambda a:a.__setitem__((1,1,1),float('nan'))),
                           ('masses',lambda a:a.__setitem__(0,0.)),
                           ('unsupported_count',lambda a:a.__setitem__(0,1))]:
            with self.subTest(key=key):
                f=self.fixture();mutate(f[key])
                with self.assertRaises(ValueError):account_world(**f)
        f=self.fixture();f['velocities']=f['velocities'][:2]
        with self.assertRaises(ValueError):account_world(**f)
        f=self.fixture();f['contact_count']=np.asarray([0.,.5,1.])
        with self.assertRaises(ValueError):account_world(**f)


if __name__=='__main__':unittest.main()
