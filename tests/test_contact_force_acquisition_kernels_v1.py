import ast
from pathlib import Path
import tempfile
import unittest
import numpy as np
import warp as wp

from labenv.contact_force_acquisition_kernels_v1 import record_channels,record_contacts


class AcquisitionKernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache=tempfile.TemporaryDirectory(prefix='autolab-force-kernels-');cls.previous=wp.config.kernel_cache_dir
        wp.config.kernel_cache_dir=cls.cache.name;wp.init()

    @classmethod
    def tearDownClass(cls):wp.config.kernel_cache_dir=cls.previous;cls.cache.cleanup()

    def test_actual_cpu_channels_keep_distinct_previous_pose_and_force_values(self):
        d='cpu';clock=wp.array([1],dtype=int,device=d)
        previous=wp.array([[0.,0.,.05,0.,0.,0.,1.]],dtype=wp.transform,device=d)
        legacy=wp.array([[0.,0.,1.,0.,0.,0.]],dtype=wp.spatial_vector,device=d)
        corrected=wp.array([[0.,0.,2.,0.,0.,0.]],dtype=wp.spatial_vector,device=d)
        poses=wp.zeros((2,1),dtype=wp.transform,device=d);oldforces=wp.zeros((2,1),dtype=wp.spatial_vector,device=d);newforces=wp.zeros((2,1),dtype=wp.spatial_vector,device=d)
        wp.launch(record_channels,dim=1,inputs=[clock,previous,legacy,corrected],outputs=[poses,oldforces,newforces],device=d)
        np.testing.assert_array_equal(poses.numpy()[1],previous.numpy())
        self.assertEqual(float(oldforces.numpy()[1,0,2]),1.);self.assertEqual(float(newforces.numpy()[1,0,2]),2.)
        self.assertEqual(int(clock.numpy()[0]),1)

    def test_contact_overflow_count_is_retained_without_silent_clipping(self):
        d='cpu';clock=wp.array([0],dtype=int,device=d);count=wp.array([3],dtype=int,device=d)
        index=wp.array([[0,-1,-1],[1,-1,-1],[2,-1,-1]],dtype=wp.vec3i,device=d)
        bary=wp.array([[1.,0.,0.]]*3,dtype=wp.vec3,device=d);shape=wp.array([0,1,0],dtype=int,device=d)
        vectors=wp.zeros(3,dtype=wp.vec3,device=d);normal=wp.array([[0.,0.,1.]]*3,dtype=wp.vec3,device=d)
        k=wp.array([1000.,2000.,3000.],dtype=float,device=d);kd=wp.array([.001]*3,dtype=float,device=d);mu=wp.array([.05]*3,dtype=float,device=d)
        counts=wp.zeros(1,dtype=int,device=d);indices=wp.full((1,2),wp.vec3i(-1,-1,-1),dtype=wp.vec3i,device=d)
        baryrows=wp.zeros((1,2),dtype=wp.vec3,device=d);shapes=wp.full((1,2),-1,dtype=int,device=d)
        pos=wp.zeros((1,2),dtype=wp.vec3,device=d);vel=wp.zeros((1,2),dtype=wp.vec3,device=d);norm=wp.zeros((1,2),dtype=wp.vec3,device=d)
        ks=wp.zeros((1,2),dtype=float,device=d);kds=wp.zeros((1,2),dtype=float,device=d);mus=wp.zeros((1,2),dtype=float,device=d)
        wp.launch(record_contacts,dim=2,inputs=[clock,count,index,bary,shape,vectors,vectors,normal,k,kd,mu],
                  outputs=[counts,indices,baryrows,shapes,pos,vel,norm,ks,kds,mus],device=d)
        self.assertEqual(int(counts.numpy()[0]),3)
        np.testing.assert_array_equal(indices.numpy()[0],index.numpy()[:2]);np.testing.assert_array_equal(ks.numpy()[0],k.numpy()[:2])
        self.assertEqual(int(clock.numpy()[0]),0)

    def test_public_notify_precedes_step_and_all_harvests_follow_same_step(self):
        source=Path(__file__).resolve().parents[1]/'labenv/spatial_process_acquisition_v1.py';tree=ast.parse(source.read_text())
        step=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='step')
        methods=[(n.lineno,n.func.attr) for n in ast.walk(step) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)]
        notify=next(line for line,name in methods if name=='coupling_notify_input_state_update')
        advance=next(line for line,name in methods if name=='step')
        public=next(line for line,name in methods if name=='coupling_harvest_proxy_wrenches')
        self.assertLess(notify,advance);self.assertLess(advance,public)
        self.assertEqual(sum(name=='step' for _,name in methods),1)


if __name__=='__main__':unittest.main()
