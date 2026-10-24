"""Independent arithmetic/adversarial contracts; no SDK, HTTP or process launch."""
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
import numpy as np

from labenv.contact_short_cycle_audit_v1 import (Archive, GUARD_SHAPES, PROFILES, clean_owned_exit,
    analyze_steps, contact_channels, gate_metrics, imposed_motion, material_state, model_identity,
    refinement_gates, schedule, verify_generation_frame, verify_method)


def contact_fixture():
    model=dict(shape_body=np.array([0,1]),particle_radius=np.full(216,.0003,dtype=np.float32),
        shape_margin=np.zeros(2,dtype=np.float32),shape_scale=np.array([[.035,.035,.003]]*2),
        body_com=np.zeros((2,3),dtype=np.float32))
    q=np.zeros((216,3),dtype=np.float32)
    q[0,2]=.003+.0003-.00002
    q[1,2]=.05-.003-.0003+.00002
    body=np.array([[0,0,0,0,0,0,1],[0,0,.05,0,0,0,1]],dtype=np.float32)
    raw=dict(output_q_m=q,particle_anchor_m=q.copy(),consumed_body_q=body,
        consumed_body_history=body.copy(),finalized_body_history=body.copy(),
        contact_count=np.array(2,dtype=np.int64),contact_indices=np.array([[0,-1,-1],[1,-1,-1]]),
        contact_shape=np.array([0,1]),contact_barycentric=np.array([[1,0,0]]*2,dtype=np.float32),
        contact_normal=np.array([[0,0,1],[0,0,-1]],dtype=np.float32),
        contact_body_pos=np.array([[.002,0,.003],[-.002,0,-.003]],dtype=np.float32),
        contact_body_vel=np.zeros((2,3),dtype=np.float32),
        body_particle_contact_penalty_k=np.full(2,1e6,dtype=np.float32),
        body_particle_contact_material_ke=np.full(2,1e6,dtype=np.float32),
        body_particle_contact_material_kd=np.full(2,.001,dtype=np.float32),
        body_particle_contact_material_mu=np.full(2,.05,dtype=np.float32),friction_epsilon=np.array(.01))
    # Contact points lie below their particles in x; use identical x to avoid
    # an unintended tangential shift in the initially stationary fixture.
    q[0,0]=.002;q[1,0]=-.002;raw['particle_anchor_m']=q.copy()
    return model,raw


def gate_fixture(substeps=64):
    n=schedule(substeps,96)['steps']
    force=np.zeros((n,2,6));force[:,0,2]=-10.;force[:,1,2]=10.
    return dict(elastic_J=np.ones(n),external_work_J=np.ones(n),min_J=np.ones(n),wrench=force)


def solid_fixture():
    index=lambda i,j,k:(i*6+j)*6+k
    rest=np.array([[-.0175+i*.007,-.015+j*.006,.0003+k*.008]
        for i in range(6) for j in range(6) for k in range(6)],dtype=np.float32)
    tets=[]
    for i in range(5):
        for j in range(5):
            for k in range(5):
                corners=[index(i+x,j+y,k+z) for x,y,z in
                    ((0,0,0),(1,0,0),(0,1,0),(1,1,0),(0,0,1),(1,0,1),(0,1,1),(1,1,1))]
                for ids in ((0,1,2,4),(1,2,3,7),(1,2,4,7),(1,4,5,7),(2,4,6,7)):
                    tet=[corners[x] for x in ids]
                    if np.linalg.det((rest[tet[1:]]-rest[tet[:1]]).T)<0:tet[1],tet[2]=tet[2],tet[1]
                    tets.append(tet)
    tets=np.array(tets,dtype=np.int32)
    D=np.moveaxis(rest[tets[:,1:]].astype(float)-rest[tets[:,:1]].astype(float),1,2)
    inv=np.linalg.inv(D).astype(np.float32);vol=np.linalg.det(D)/6
    masses=np.zeros(216)
    for corner in range(4):np.add.at(masses,tets[:,corner],vol*(.008/(.035*.03*.04))/4.)
    masses=masses.astype(np.float32)
    colors=np.array([(i%2)^((j%2)*2)^((k%2)*3) for i in range(6) for j in range(6) for k in range(6)],dtype=np.int32)
    groups=[np.flatnonzero(colors==color) for color in range(4)]
    body=np.array([[0,0,-.003,0,0,0,1],[0,0,float(np.ptp(rest[:,2]))+.00365,0,0,0,1]],dtype=np.float32)
    scale=np.array([[.035,.035,.003]]*2,dtype=np.float32)
    surfaces=[float(body[0,2]+scale[0,2]),float(body[1,2]-scale[1,2])]
    radius=float(np.float32(.0003))
    gaps=np.stack((rest[:,2].astype(float)-surfaces[0]-radius,
                   surfaces[1]-rest[:,2].astype(float)-radius),axis=1)
    model=dict(rest_positions_m=rest,tetrahedra=tets,particle_mass=masses,particle_inv_mass=1/masses,
        particle_flags=np.ones(216,dtype=np.int32),particle_world=np.zeros(216,dtype=np.int32),
        particle_radius=np.full(216,.0003,dtype=np.float32),tet_poses=inv,
        tet_materials=np.tile([50000./2.6,50000.*.3/(1.3*.4),.2],(625,1)).astype(np.float32),
        tri_materials=np.zeros((300,5),dtype=np.float32),edge_bending_properties=np.zeros((450,2),dtype=np.float32),
        gravity=np.zeros((1,3),dtype=np.float32),body_flags=np.full(2,2,dtype=np.int32),body_com=np.zeros((2,3),dtype=np.float32),
        body_world=np.zeros(2,dtype=np.int32),shape_world=np.zeros(2,dtype=np.int32),shape_body=np.arange(2,dtype=np.int32),
        shape_margin=np.zeros(2,dtype=np.float32),shape_scale=scale,shape_type=np.full(2,7,dtype=np.int32),particle_colors=colors,
        particle_color_groups=np.concatenate(groups),particle_color_group_sizes=np.array([len(g) for g in groups]),
        initial_particle_q_m=rest.copy(),initial_particle_qd_m_s=np.zeros_like(rest),initial_body_q=body,
        initial_body_qd=np.zeros((2,6),dtype=np.float32),initial_solver_body_history=body.copy(),
        initial_planar_gaps_m=gaps,initial_penalty_reference_J=np.array(.5e6*np.sum(np.maximum(-gaps,0)**2)))
    return model


class ShortCycleIndependentAuditTests(unittest.TestCase):
    def test_actual_model_geometry_mass_material_and_colors_cannot_be_relabelled(self):
        model=solid_fixture();self.assertAlmostEqual(model_identity(model)['mass'].sum(),.008,places=8)
        for key,index,value in [('particle_flags',0,0),('particle_mass',0,0),('particle_colors',0,2)]:
            bad=copy.deepcopy(model);bad[key][index]=value
            with self.assertRaises(ValueError):model_identity(bad)

    def test_complete_raw_empty_force_cycle_never_qualifies_and_clock_tampering_refuses(self):
        model=solid_fixture();cfg=schedule(64,96);journal=[]
        for step in range(cfg['steps']):
            _,phase=imposed_motion(step,64,float(np.ptp(model['rest_positions_m'][:,2])))
            journal.append(dict(step=step,path=f'steps/step-{step:06d}.npz',drive_time_s=step*cfg['dt_s'],
                acquisition_time_s=(step+1)*cfg['dt_s'],phase=phase,issued_calls=step+1,returned_calls=step+1,
                original_iteration_calls=(step+1)*96,relaxation_stage_calls=(step+1)*96))
        def stream():
            prior=model['initial_body_q'].copy();q=model['rest_positions_m']
            for step in range(cfg['steps']):
                distance,_=imposed_motion(step,64,float(np.ptp(q[:,2])))
                body=model['initial_body_q'].copy();body[1,2]=np.float32(float(model['initial_body_q'][1,2])-distance)
                raw=dict(input_q_m=q,input_qd_m_s=np.zeros_like(q),output_q_m=q,output_qd_m_s=np.zeros_like(q),
                    dt_s=np.array(cfg['dt_s']),q_before_m=q,q_after_m=q,previous_m=q,
                    input_body_q=body,output_body_q=body,input_body_qd=np.zeros((2,6),dtype=np.float32),
                    output_body_qd=np.concatenate(((body[:,:3]-prior[:,:3])/np.float32(cfg['dt_s']),np.zeros((2,3),dtype=np.float32)),axis=1),
                    history_before_notify=prior,history_after_notify=prior,consumed_body_history=prior,
                    consumed_body_q=body,consumed_body_qd=np.zeros((2,6),dtype=np.float32),input_body_qd_after_notify=np.zeros((2,6),dtype=np.float32),
                    finalized_body_history=body,particle_anchor_m=q,inertia_m=q,input_particle_force_N=np.zeros_like(q),
                    original_q_before_m=q,original_q_after_m=q,displacement_before_m=np.zeros_like(q),original_displacement_after_m=np.zeros_like(q),
                    collision_reference_m=q,relaxed_q_m=q,relaxed_displacement_m=np.zeros_like(q),state_out_q_m=q,numerical_factor=np.array(.25),
                    contact_count=np.array(0,dtype=np.int64),contact_indices=np.empty((0,3),dtype=np.int32),contact_shape=np.empty(0,dtype=np.int32),
                    friction_epsilon=np.array(.01),public_wrench=np.zeros((2,6)),corrected_consumed_history_wrench=np.zeros((2,6)),legacy_postfinalize_wrench=np.zeros((2,6)))
                for name in ('contact_barycentric','contact_normal','contact_body_pos','contact_body_vel'):raw[name]=np.empty((0,3),dtype=np.float32)
                for name in ('penalty_k','material_ke','material_kd','material_mu'):raw['body_particle_contact_'+name]=np.empty(0,dtype=np.float32)
                for name,shape in GUARD_SHAPES.items():raw['guard_before_'+name]=raw['guard_after_'+name]=np.zeros(shape,dtype=np.float32)
                yield raw
                prior=body.copy()
        result=analyze_steps(model,stream(),journal,64,96)
        self.assertFalse(result['metrics']['accepted']);self.assertEqual(result['metrics']['actual_steps'],360)
        self.assertFalse(result['closed_energy_law_qualified'])
        journal[1]['drive_time_s']+=cfg['dt_s']
        with self.assertRaises(ValueError):analyze_steps(model,stream(),journal,64,96)

    def test_exact_nonvacuous_clocks_and_true_height_stroke(self):
        self.assertEqual(sum(schedule(s,i)['steps'] for s,i in PROFILES),2160)
        self.assertEqual(sum(schedule(s,i)['steps']*i for s,i in PROFILES),311040)
        for s,i in PROFILES:
            config=schedule(s,i)
            self.assertEqual(len(config['common_hold_indices']),13)
            np.testing.assert_allclose((config['common_hold_indices']+1)*config['dt_s'],np.arange(38,51)/960.,rtol=0,atol=1e-17)
            self.assertEqual(imposed_motion(26*(s//16),s,.04),(.00005+.0032,'hold'))
            self.assertEqual(imposed_motion(66*(s//16),s,.04),(0.,'settle'))
        with self.assertRaises(ValueError):schedule(32,96)

    def test_per_contact_force_torque_and_friction_law(self):
        model,raw=contact_fixture()
        result=contact_channels(model,raw,.001)
        np.testing.assert_allclose(result['wrench'][:,2],[-20.,20.],rtol=2e-4,atol=.001)
        # Torque about each actual body COM is reconstructed, not discarded.
        np.testing.assert_allclose(result['wrench'][:,4],[.04,.04],rtol=2e-4,atol=1e-6)
        raw['particle_anchor_m'][:,0]-=np.float32(.001)
        sliding=contact_channels(model,raw,.001)
        np.testing.assert_allclose(sliding['per_contact_particle_force_N'][:,0],[-1.,-1.],rtol=2e-4,atol=1e-4)
        self.assertGreater(sliding['endpoint_friction_work_J'],0.)
        self.assertEqual(len(sliding['engaged_pairs']),2)

    def test_consumed_vs_finalized_history_is_not_interchangeable(self):
        model,raw=contact_fixture()
        raw['consumed_body_history'][1,2]+=np.float32(.0001)
        corrected=contact_channels(model,raw,.001)
        legacy=contact_channels(model,raw,.001,history_key='finalized_body_history')
        self.assertGreater(corrected['wrench'][1,2],legacy['wrench'][1,2])

    def test_missing_nonfinite_overflow_duplicate_rotating_contacts_refuse(self):
        model,raw=contact_fixture()
        for mutate in (
            lambda r:r.update(contact_count=np.array(513)),
            lambda r:r['contact_normal'].__setitem__((0,2),np.nan),
            lambda r:r['consumed_body_q'].__setitem__((0,3),.1),
            lambda r:r['contact_indices'].__setitem__(1,[0,-1,-1]) or r['contact_shape'].__setitem__(1,0),
        ):
            bad=copy.deepcopy(raw);mutate(bad)
            with self.assertRaises(ValueError):contact_channels(model,bad,.001)
        bad=copy.deepcopy(raw);del bad['particle_anchor_m']
        with self.assertRaises(KeyError):contact_channels(model,bad,.001)

    def test_dense_imbalance_and_whole_cycle_minimum_do_not_pass_sparse_grid(self):
        series=gate_fixture()
        self.assertTrue(gate_metrics(series,64,96,.008)['accepted'])
        index=schedule(64,96)['common_hold_indices'][0]+1
        self.assertNotIn(index,schedule(64,96)['common_hold_indices'])
        series['wrench'][index,0,2]=-5.
        result=gate_metrics(series,64,96,.008)
        self.assertEqual(result['mean_vector_force_imbalance'],0.)
        self.assertEqual(result['maximum_all_substep_axial_imbalance'],.5)
        self.assertFalse(result['accepted'])
        series=gate_fixture();series['min_J'][0]=.1
        self.assertFalse(gate_metrics(series,64,96,.008)['accepted'])
        series=gate_fixture();series['wrench']*=-1.
        self.assertFalse(gate_metrics(series,64,96,.008)['accepted'])

    def test_strict_work_limits_empty_and_nonfinite_hold_refuse(self):
        for ratio in (.8,1.2):
            series=gate_fixture();series['external_work_J'][:]=ratio
            self.assertFalse(gate_metrics(series,64,96,.008)['accepted'])
        series=gate_fixture();series['elastic_J']=series['elastic_J'][:0]
        with self.assertRaises(ValueError):gate_metrics(series,64,96,.008)
        series=gate_fixture();series['elastic_J'][160]=np.nan
        with self.assertRaises(ValueError):gate_metrics(series,64,96,.008)

    def test_all_four_single_parameter_refinements_and_strict_two_percent(self):
        cases={p:dict(energy_J=1.,reaction_N=1.,work_J=1.) for p in PROFILES}
        result=refinement_gates(cases)
        self.assertTrue(result['passed']);self.assertEqual(len(result['comparisons']),4)
        cases[(64,96)]['work_J']=.98
        self.assertFalse(refinement_gates(cases)['passed'])
        del cases[(128,192)]
        with self.assertRaises(ValueError):refinement_gates(cases)

    def test_endpoint_elastic_gradient_and_objective_damping(self):
        rest=np.array([[0.,0,0],[1.,0,0],[0,1.,0],[0,0,1.]])
        tets=np.array([[0,1,2,3]]);inv=np.eye(3)[None]
        materials=np.array([[3.,5.,.2]])
        q=rest*np.array([.98,.97,.95]);direction=rest*np.array([.1,.2,.3]);eps=1e-6
        a=material_state(inv,tets,materials,q,q-eps*direction,.001)
        plus=material_state(inv,tets,materials,q+eps*direction,q,.001)['elastic_J']
        minus=material_state(inv,tets,materials,q-eps*direction,q,.001)['elastic_J']
        self.assertAlmostEqual(a['endpoint_elastic_work_J']/eps,(plus-minus)/(2*eps),places=8)
        self.assertGreater(a['endpoint_material_damping_work_J'],0.)
        rotation=np.array([[0.,-1,0],[1,0,0],[0,0,1]])
        rigid=material_state(inv,tets,materials,rest@rotation.T,rest,.001)
        self.assertAlmostEqual(rigid['elastic_J'],0.,places=12)
        self.assertAlmostEqual(rigid['endpoint_material_damping_work_J'],0.,places=12)

    def test_coherent_displacement_and_all_undeclared_guards(self):
        ref=np.zeros((216,3),dtype=np.float32)
        d0=np.zeros_like(ref);d1=np.full_like(ref,.001);relaxed=d1*np.float32(.25)
        raw=dict(original_q_before_m=ref+d0,original_q_after_m=ref+d1,
            displacement_before_m=d0,original_displacement_after_m=d1,collision_reference_m=ref,
            relaxed_q_m=ref+relaxed,relaxed_displacement_m=relaxed,state_out_q_m=ref+relaxed,numerical_factor=np.array(.25))
        for name,shape in GUARD_SHAPES.items():
            raw['guard_before_'+name]=np.zeros(shape,dtype=np.float32)
            raw['guard_after_'+name]=np.zeros(shape,dtype=np.float32)
        self.assertTrue(verify_method(raw))
        raw['guard_after_body_history'][0,0]=1.
        with self.assertRaises(ValueError):verify_method(raw)
        raw['guard_after_body_history'][0,0]=0.;raw['relaxed_displacement_m'][0,0]=.001
        with self.assertRaises(ValueError):verify_method(raw)

    def test_interrupted_or_forced_cleanup_zero_exit_never_qualifies(self):
        owner=dict(status='exited',returncode=0,stopped=True)
        self.assertTrue(clean_owned_exit(owner))
        for key in ('forced_kill','interruption_signal','termination_signal'):
            self.assertFalse(clean_owned_exit({**owner,key:2}))
        self.assertFalse(clean_owned_exit({**owner,'returncode':False}))

    def test_source_raw_hash_drift_and_truncated_journal_refuse(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/'record.json';path.write_text('{"value":1}\n')
            original=hashlib.sha256(path.read_bytes()).hexdigest();archive=Archive(root)
            self.assertEqual(archive.json(path,original),{'value':1})
            path.write_text('{"value":2}\n')
            with self.assertRaises(ValueError):archive.json(path,original)
            path.write_text('{"step":0}')
            digest=hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaises(ValueError):archive.journal(path,digest)
            with self.assertRaises(ValueError):archive.pin(root.parent/'escaped.json')

    def test_live_generation_parent_lifetime_and_cpu_environment_are_exact(self):
        root=Path('/declared-checkout');pid,ticks,parent=900001,200001,900000
        command=[str(root/'.cache/python-stability-001/install/bin/python3.12'),'actual-script']
        fields=['S',str(parent)]+['0']*17+[str(ticks)]
        raw=f'{pid} (python3.12) '+ ' '.join(fields)+'\n'
        life=dict(started_utc='2026-10-24T00:00:00+00:00',finished_utc='2026-10-24T00:01:00+00:00')
        frame=dict(pid=pid,start_ticks=ticks,stat_before=raw,stat_after=raw,argv=command,
            cwd=str(root),observed_utc_start='2026-10-24T00:00:30+00:00',
            environment=dict(CUDA_VISIBLE_DEVICES='',PYTHONNOUSERSITE='1',PYTHONPATH=str(root/'integrations/contact_cpu_bootstrap_v1')),
            maps=command[0])
        self.assertTrue(verify_generation_frame(frame,pid,ticks,command,parent,root,life,native_environment=True))
        with self.assertRaises(ValueError):verify_generation_frame(frame,pid,ticks,command,parent+1,root,life,native_environment=True)
        frame['observed_utc_start']='2026-10-24T00:02:00+00:00'
        with self.assertRaises(ValueError):verify_generation_frame(frame,pid,ticks,command,parent,root,life,native_environment=True)


if __name__=='__main__':unittest.main()
