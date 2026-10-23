"""CPU execution of actual diagnostic kernels; no CUDA device or physics worker."""
import unittest
import tempfile
import numpy as np
import warp as wp

from labenv.contact_protocol_v1 import PROTOCOL_IDS,position_at,protocol_spec
from labenv.spatial_protocol_kernels_v1 import drive,record_nodes,record_bodies,record_work,record_contacts


class SpatialProtocolKernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache=tempfile.TemporaryDirectory(prefix='autolab-contact-kernels-')
        cls.previous_cache=wp.config.kernel_cache_dir
        wp.config.kernel_cache_dir=cls.cache.name
        wp.init()

    @classmethod
    def tearDownClass(cls):
        wp.config.kernel_cache_dir=cls.previous_cache
        cls.cache.cleanup()

    def test_actual_cpu_motion_kernel_matches_declared_clock(self):
        device='cpu';dt=1/3840
        clock=wp.zeros(1,dtype=int,device=device);upper=wp.array([0],dtype=int,device=device)
        origins=wp.array([[0.,0.,0.]],dtype=wp.vec3,device=device)
        initial=wp.array([.05],dtype=float,device=device);seat=wp.array([.047],dtype=float,device=device)
        final=wp.array([.043],dtype=float,device=device);q=wp.zeros(1,dtype=wp.transform,device=device);qd=wp.zeros(1,dtype=wp.spatial_vector,device=device)
        for pid in PROTOCOL_IDS:
            spec=protocol_spec(pid)
            times=wp.array([spec[k] for k in ('warmup_s','approach_s','dwell_s','load_s','hold_s','return_s')],dtype=float,device=device)
            for t in (0.,.2,.3,.4,.5,.7,1.,1.1,1.4,1.6,1.8,2.,3.,5.):
                tick=round(t/dt);clock.assign([tick]);actual_t=tick*dt
                wp.launch(drive,dim=1,inputs=[clock,dt,upper,origins,initial,seat,final,times,2 if pid=='original-linear' else int(spec['smooth'])],outputs=[q,qd],device=device)
                expected=position_at(actual_t,.05,.047,.043,spec)
                self.assertAlmostEqual(float(q.numpy()[0,2]),expected,places=7)
                self.assertAlmostEqual(float(qd.numpy()[0,2]),(position_at(actual_t+dt,.05,.047,.043,spec)-expected)/dt,delta=1e-4)

    def test_actual_cpu_acquisition_records_without_advancing_clock(self):
        d='cpu';clock=wp.array([1],dtype=int,device=d)
        q=wp.array([[0.,0.,.0002]],dtype=wp.vec3,device=d);qd=wp.array([[0.,0.,.003]],dtype=wp.vec3,device=d)
        nq=wp.zeros((3,1),dtype=wp.vec3,device=d);nv=wp.zeros((3,1),dtype=wp.vec3,device=d)
        bq=wp.array([[0.,0.,0.,0.,0.,0.,1.]],dtype=wp.transform,device=d)
        bv=wp.zeros(1,dtype=wp.spatial_vector,device=d);bf=wp.array([[0.,0.,2.,0.,0.,0.]],dtype=wp.spatial_vector,device=d)
        aq=wp.zeros((3,1),dtype=wp.transform,device=d);av=wp.zeros((3,1),dtype=wp.spatial_vector,device=d);af=wp.zeros((3,1),dtype=wp.spatial_vector,device=d)
        history=wp.array([[2.,.05,.002]],dtype=float,ndim=2,device=d);work=wp.zeros((3,1),dtype=float,device=d)
        wp.launch(record_nodes,dim=1,inputs=[clock,q,qd],outputs=[nq,nv],device=d)
        wp.launch(record_bodies,dim=1,inputs=[clock,bq,bv,bf],outputs=[aq,av,af],device=d)
        wp.launch(record_work,dim=1,inputs=[clock,history],outputs=[work],device=d)
        potential=wp.zeros((3,1),dtype=float,device=d);depth=wp.zeros((3,1),dtype=float,device=d)
        count=wp.zeros((3,1),dtype=int,device=d);unsupported=wp.zeros((3,1),dtype=int,device=d)
        kmin=wp.full((3,1),1e30,dtype=float,device=d);kmax=wp.zeros((3,1),dtype=float,device=d)
        wp.launch(record_contacts,dim=1,inputs=[clock,wp.array([1],dtype=int,device=d),wp.array([[0,-1,-1]],dtype=wp.vec3i,device=d),
            wp.array([[1.,0.,0.]],dtype=wp.vec3,device=d),wp.array([0],dtype=int,device=d),wp.zeros(1,dtype=wp.vec3,device=d),
            wp.array([[0.,0.,1.]],dtype=wp.vec3,device=d),q,wp.array([.0003],dtype=float,device=d),bq,
            wp.zeros(1,dtype=float,device=d),wp.array([0],dtype=int,device=d),wp.array([0],dtype=int,device=d),wp.array([1e6],dtype=float,device=d)],
            outputs=[potential,depth,count,unsupported,kmin,kmax],device=d)
        np.testing.assert_allclose(nq.numpy()[1],q.numpy());np.testing.assert_allclose(nv.numpy()[1],qd.numpy())
        self.assertAlmostEqual(float(work.numpy()[1,0]),.002,places=8)
        self.assertAlmostEqual(float(potential.numpy()[1,0]),.005,places=7)
        self.assertEqual(int(count.numpy()[1,0]),1);self.assertEqual(int(unsupported.numpy()[1,0]),0)
        self.assertEqual(int(clock.numpy()[0]),1)
        self.assertEqual(float(kmin.numpy()[1,0]),1e6);self.assertEqual(float(kmax.numpy()[1,0]),1e6)


if __name__=='__main__':unittest.main()
