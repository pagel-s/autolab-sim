import unittest
import numpy as np

from labenv.contact_force_reconstruction_v1 import vertex_contact_forces


class ContactForceReconstructionTests(unittest.TestCase):
    def fixture(self):
        return dict(particle_q=np.asarray([[[0.,0.,.0099]]],dtype=np.float32),particle_prev=np.asarray([[[0.,0.,.00995]]],dtype=np.float32),
            body_q=np.asarray([[[0.,0.,.01,0.,0.,0.,1.]]],dtype=np.float32),body_prev=np.asarray([[[0.,0.,.0101,0.,0.,0.,1.]]],dtype=np.float32),
            indices=np.asarray([[[0,-1,-1]]]),barycentric=np.asarray([[[1.,0.,0.]]]),shape=np.asarray([[0]]),
            body_pos=np.zeros((1,1,3)),body_vel=np.zeros((1,1,3)),normal=np.asarray([[[0.,0.,-1.]]]),
            penalty=np.asarray([[1000.]]),kd=np.asarray([[.001]]),mu=np.asarray([[0.]]),counts=np.asarray([1]),
            particle_radius=np.asarray([.0003]),shape_body=np.asarray([0]),shape_margin=np.asarray([0.]),dt_s=.0001,friction_epsilon=.01)

    def test_pre_step_history_changes_damping_without_changing_normal_penalty(self):
        f=self.fixture();correct=vertex_contact_forces(**f)
        f['body_prev']=f['body_q'].copy();legacy=vertex_contact_forces(**f)
        self.assertAlmostEqual(float(correct['body_force_N'][0,0,2]),.2005,places=5)
        self.assertAlmostEqual(float(legacy['body_force_N'][0,0,2]),.2,places=5)
        np.testing.assert_array_equal(correct['penalty_potential_J'],legacy['penalty_potential_J'])

    def test_pre_step_tangential_motion_is_required_for_coulomb_force(self):
        f=self.fixture();f['particle_prev']=f['particle_q'].copy();f['body_prev']=f['body_q'].copy();f['body_prev'][0,0,0]=-.0002
        f['kd'][:]=0.;f['mu'][:]=.1
        corrected=vertex_contact_forces(**f);self.assertAlmostEqual(float(corrected['body_force_N'][0,0,0]),-.02,places=5)
        f['body_prev']=f['body_q'].copy();legacy=vertex_contact_forces(**f)
        self.assertEqual(float(legacy['body_force_N'][0,0,0]),0.)

    def test_overflow_fractional_and_nonvertex_records_refused(self):
        for kind in ('overflow','fraction','triangle','rotation'):
            f=self.fixture()
            if kind=='overflow':f['counts'][0]=2
            elif kind=='fraction':f['counts']=np.asarray([.5])
            elif kind=='triangle':f['indices'][0,0,1]=0
            else:f['body_q'][0,0,3]=.1
            with self.subTest(kind=kind),self.assertRaises(ValueError):vertex_contact_forces(**f)


if __name__=='__main__':unittest.main()
