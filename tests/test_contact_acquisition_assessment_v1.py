"""Independent sensor arithmetic fixtures; none are a native physical result."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from labenv.contact_acquisition_law_assessment_v1 import (
    ALL_FIELDS, EXTRA_FIELDS, TOLERANCES, reconstruct_contact_channels, _force_chunk)
from labenv.contact_acquisition_assessment_v1 import (
    assess_acquisition_probe, assess_acquisition_batch, verify_acquisition_projection, SOURCES, PRODUCER_FILES)


def batch_fixture(folder):
    """Extend the separately hand-authored zero-response112 fixture.

    It deliberately has no engaged contact and zero assay energy. A faithful
    sensor projection must therefore remain scientifically unqualified.
    """
    from tests.test_contact_protocol_assessment_v1 import write_batch
    jobs=write_batch(folder);folder=Path(folder)
    with np.load(folder/'substep-states.npz',allow_pickle=False)as stored:
        a={k:stored[k]for k in stored.files}
    n=len(a['body_q']);cap=512
    zeros=lambda shape:np.zeros(shape,dtype=np.float32)
    history=np.concatenate((a['initial_body_q'][None],a['body_q'][:-1]),axis=0)
    a.update(history_body_q_prev=history,before_notify_body_history=history.copy(),after_notify_body_history=history.copy(),
        before_notify_body_qd=zeros((n,4,6)),after_notify_body_qd=zeros((n,4,6)),body_flags=np.full(4,2,dtype=np.int32),
        legacy_body_f=zeros((n,4,6)),corrected_private_body_f=zeros((n,4,6)),legacy_work_J=zeros((n,2)),
        corrected_private_work_J=zeros((n,2)),contact_record_count=np.zeros(n,dtype=np.int32),
        contact_indices=np.full((n,cap,3),-1,dtype=np.int32),contact_barycentric=zeros((n,cap,3)),
        contact_shape=np.full((n,cap),-1,dtype=np.int32),contact_body_pos=zeros((n,cap,3)),contact_body_vel=zeros((n,cap,3)),
        contact_normal=zeros((n,cap,3)),contact_penalty_N_m=zeros((n,cap)),contact_kd_N_s_m=zeros((n,cap)),contact_mu=zeros((n,cap)),
        body_com_m=zeros((4,3)),friction_epsilon=np.asarray(.01,dtype=np.float32))
    a['body_qd'][:,:,:3]=(a['body_q'][:,:,:3]-history[:,:,:3])/(1/1920.)
    np.savez_compressed(folder/'substep-states.npz',**a)
    sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    save=lambda path,value:path.write_text(json.dumps(value)+'\n')
    batch=json.loads((folder/'batch.json').read_bytes())
    batch['source_sha256']={}
    for name in PRODUCER_FILES:
        path=folder/name;path.write_text('# Hand-authored software fixture only\n');batch['source_sha256'][name]=sha(path)
    batch['substep_state_artifact'].update(sha256=sha(folder/'substep-states.npz'),bytes=(folder/'substep-states.npz').stat().st_size)
    sensor=reconstruct_contact_channels(a,1/1920.)
    batch['force_acquisition']=dict(schema_version='native-public-contact-force-acquisition-1',
        primary='SolverVBD.coupling_notify_input_state_update BEFORE step + coupling_harvest_proxy_wrenches AFTER step',
        previous_pose_snapshot='actual body history after public notify and before step',
        legacy_comparison='private body-particle harvest with already-advanced poststep body_q_prev; not qualified',
        corrected_private_comparison='same private harvest with retained pre-step history',full_active_contact_input_records=True,
        contact_record_capacity=512,extra_physics_steps=0,initial_public_api_warmup_preserved_physical_state=True,
        public_notify_may_change_effective_solve_history=True,pure_readback_only_change_claimed=False,
        comparison_tolerances=TOLERANCES,
        acquisition_time_convention='row r stores poststep particles with kinematic platen explicitly driven at r*dt; row timestamp is (r+1)*dt')
    batch['force_path_comparison']=dict(sensor['producer_projection'],
        scope='Three sensor paths on the same actual poststep state; cross-run physics identity is not assumed')
    batch.update(contact_record_overflow=False,maximum_active_contact_records=0)
    for world,result in enumerate(batch['results']):
        case=folder/f'job-{world}';account=json.loads((case/'substep-accounting.json').read_bytes())
        account['substep_state_sha256']=batch['substep_state_artifact']['sha256'];save(case/'substep-accounting.json',account)
        trace=json.loads((case/'spatial-trace.json').read_bytes());trace['substep_state_artifact']=batch['substep_state_artifact']
        trace['substep_accounting_artifact']['sha256']=sha(case/'substep-accounting.json')
        trace['force_acquisition']=batch['force_acquisition'];trace['force_path_comparison']=batch['force_path_comparison']
        for frame in trace['frames']:
            frame.update(legacy_upper_reaction_N=[0.,0.,0.],corrected_private_upper_reaction_N=[0.,0.,0.],
                legacy_external_platen_work_J=0.,corrected_private_external_platen_work_J=0.)
        save(case/'spatial-trace.json',trace);result['trace_sha256']=sha(case/'spatial-trace.json')
        result['substep_accounting_sha256']=sha(case/'substep-accounting.json')
    save(folder/'batch.json',batch)
    return jobs


def contact_fixture():
    n=3;cap=512;dt=.001
    q=np.asarray([[[0.,0.,.0068],[.25,0.,.0068]]]*n,dtype=np.float32)
    body=np.asarray([[0.,0.,0.,0.,0.,0.,1.],[0.,0.,.01,0.,0.,0.,1.],
                     [.25,0.,0.,0.,0.,0.,1.],[.25,0.,.01,0.,0.,0.,1.]],dtype=np.float32)
    bq=np.repeat(body[None],n,axis=0)
    for row in range(n):bq[row,[1,3],2]-=row*.0001
    initial_body=body.copy();initial_body[[1,3],2]+=.0001
    history=np.concatenate((initial_body[None],bq[:-1]),axis=0)
    zero=lambda shape:np.zeros(shape,dtype=np.float32)
    a=dict(node_q_m=q,node_qd_m_s=zero(q.shape),body_q=bq,body_qd=zero((n,4,6)),body_f=zero((n,4,6)),
        work_J=zero((n,2)),contact_potential_J=zero((n,2)),maximum_penetration_m=zero((n,2)),
        contact_count=np.ones((n,2),dtype=np.int32),unsupported_contact_count=np.zeros((n,2),dtype=np.int32),
        penalty_min_N_m=np.full((n,2),1e6,dtype=np.float32),penalty_max_N_m=np.full((n,2),1e6,dtype=np.float32),
        rest_positions_m=q[0].copy(),tetrahedra=np.zeros((0,4),dtype=np.int32),particle_mass_kg=np.ones(2,dtype=np.float32),
        initial_body_q=initial_body,initial_body_qd=zero((4,6)),initial_node_q_m=q[0].copy(),initial_node_qd_m_s=zero((2,3)),
        particle_radius_m=np.full(2,.0003,dtype=np.float32),shape_body=np.arange(4,dtype=np.int32),
        shape_margin_m=zero(4),particle_world=np.arange(2,dtype=np.int32),body_world=np.repeat([0,1],2).astype(np.int32),
        upper_ids=np.asarray([1,3],dtype=np.int32),lower_ids=np.asarray([0,2],dtype=np.int32),
        history_body_q_prev=history.copy(),before_notify_body_history=history.copy(),after_notify_body_history=history.copy(),
        before_notify_body_qd=zero((n,4,6)),after_notify_body_qd=zero((n,4,6)),body_flags=np.full(4,2,dtype=np.int32),
        legacy_body_f=zero((n,4,6)),corrected_private_body_f=zero((n,4,6)),legacy_work_J=zero((n,2)),
        corrected_private_work_J=zero((n,2)),contact_record_count=np.full(n,2,dtype=np.int32),
        contact_indices=np.full((n,cap,3),-1,dtype=np.int32),contact_barycentric=zero((n,cap,3)),
        contact_shape=np.full((n,cap),-1,dtype=np.int32),contact_body_pos=zero((n,cap,3)),contact_body_vel=zero((n,cap,3)),
        contact_normal=zero((n,cap,3)),contact_penalty_N_m=zero((n,cap)),contact_kd_N_s_m=zero((n,cap)),
        contact_mu=zero((n,cap)),body_com_m=zero((4,3)),friction_epsilon=np.asarray(.001,dtype=np.float32))
    a['contact_indices'][:,0,0]=0;a['contact_indices'][:,1,0]=1
    a['contact_shape'][:,:2]=[1,3];a['contact_barycentric'][:,:2,0]=1.
    a['contact_body_pos'][:,:2,2]=-.003;a['contact_normal'][:,:2,2]=-1.
    a['contact_penalty_N_m'][:,:2]=1e6;a['contact_kd_N_s_m'][:,:2]=.001;a['contact_mu'][:,:2]=.05
    a['body_qd'][:,:,:3]=(bq[:,:,:3]-history[:,:,:3])/dt
    corrected,potential,depth,*_=_force_chunk(a,0,n,dt,history)
    legacy,*_=_force_chunk(a,0,n,dt,bq)
    a['body_f']=corrected.astype(np.float32);a['corrected_private_body_f']=a['body_f'].copy()
    a['legacy_body_f']=legacy.astype(np.float32)
    for world,upper in enumerate((1,3)):
        z=bq[:,upper,2].astype(float);previous_z=np.r_[float(initial_body[upper,2]),z[:-1]]
        for key,wrench in [('work_J',corrected),('corrected_private_work_J',corrected),('legacy_work_J',legacy)]:
            f=wrench[:,upper,2];a[key][:,world]=np.cumsum(.5*(np.r_[0.,f[:-1]]+f)*(previous_z-z))
    a['contact_potential_J']=potential[:,:2].copy();a['maximum_penetration_m']=depth[:,:2].copy()
    assert set(a)==ALL_FIELDS
    return a,dt


class ContactAcquisitionAssessmentTests(unittest.TestCase):
    def test_full_raw_projection_is_checked_without_qualifying_zero_response(self):
        with tempfile.TemporaryDirectory()as folder:
            path=Path(folder)/'batch';jobs=batch_fixture(path)
            result=assess_acquisition_batch(path,jobs,'original-linear',32)
            self.assertTrue(result['raw_integrity_verified'])
            self.assertFalse(result['numerical_domain_accepted'])
            self.assertFalse(result['independent_sensor_path_verified'])
            self.assertEqual([w['accepted']for w in result['worlds']],[False,False])
            batch=json.loads((path/'batch.json').read_bytes())
            # A rehashed secondary trace edit still must match the actual
            # retained substep at its exact frame index.
            trace_path=path/'job-0/spatial-trace.json';trace=json.loads(trace_path.read_bytes())
            trace['frames'][0]['legacy_upper_reaction_N'][2]=1.
            trace_path.write_text(json.dumps(trace)+'\n')
            batch['results'][0]['trace_sha256']=hashlib.sha256(trace_path.read_bytes()).hexdigest()
            (path/'batch.json').write_text(json.dumps(batch)+'\n')
            with self.assertRaisesRegex(ValueError,'Sparse secondary sensor channel'):
                assess_acquisition_batch(path,jobs,'original-linear',32)

    def test_hand_penalty_and_history_damping_are_separate_channels(self):
        a,dt=contact_fixture();result=reconstruct_contact_channels(a,dt,chunk_rows=1)
        self.assertTrue(result['all_independent_sensor_checks_passed'])
        force=result['independent_corrected_wrench'][:,1,2]
        legacy=result['independent_legacy_wrench'][:,1,2]
        # 100um indentation at1e6N/m gives100N; before-step platen
        # displacement contributes additional kd/dt*100um=0.0001N.
        np.testing.assert_allclose(force,[100.0001,200.0001,300.0001],atol=.001,rtol=0.)
        # At300N float32 quantizes the0.1mN damping increment (one ULP is
        # about30uN). This is a hand-law fixture, not a relaxed physics gate.
        np.testing.assert_allclose(force-legacy,.0001,atol=1.6e-5,rtol=0.)
        self.assertTrue(np.all(force>legacy))
        np.testing.assert_allclose(result['independent_contact_potential_J'],np.repeat([[.005],[.02],[.045]],2,axis=1),atol=1e-6)
        self.assertEqual(result['engaged_contact_records_per_world'],[3,3])

    def test_changed_history_torque_work_and_zero_contacts_remain_false(self):
        original,dt=contact_fixture()
        for name,mutate,expected in [
            ('history',lambda a:a['history_body_q_prev'].__setitem__((slice(None),1,2),.01),'public_snapshot_matches_actual_post_notify_history'),
            ('torque',lambda a:a['body_f'].__setitem__((slice(None),1,3),.001),'independent_corrected_torque_matches_public'),
            ('work',lambda a:a['legacy_work_J'].__setitem__((slice(None),0),.01),'independent_legacy_work_matches')]:
            a=deepcopy(original);mutate(a)
            with self.subTest(name=name):self.assertFalse(reconstruct_contact_channels(a,dt)['checks'][expected])
        a=deepcopy(original);a['contact_record_count'][:]=0
        result=reconstruct_contact_channels(a,dt)
        self.assertFalse(result['checks']['both_worlds_have_nonvacuous_engaged_contacts'])
        self.assertFalse(result['all_independent_sensor_checks_passed'])

    def test_cross_world_overflow_duplicate_material_rotation_and_normal_rejected(self):
        original,dt=contact_fixture()
        def duplicate(a):
            a['contact_record_count'][:]=3
            for key in ('contact_indices','contact_barycentric','contact_shape','contact_body_pos','contact_body_vel','contact_normal','contact_penalty_N_m','contact_kd_N_s_m','contact_mu'):
                a[key][:,2]=a[key][:,0]
        attacks=[lambda a:a['contact_shape'].__setitem__((slice(None),0),3),
            lambda a:a['contact_record_count'].__setitem__(slice(None),513),duplicate,
            lambda a:a['contact_kd_N_s_m'].__setitem__((slice(None),0),0.),
            lambda a:a['history_body_q_prev'].__setitem__((0,1,3),.5),
            lambda a:a['contact_normal'].__setitem__((0,0,slice(None)),[1.,0.,0.]),
            lambda a:a['contact_indices'].__setitem__((0,0,1),1),
            lambda a:a['contact_body_pos'].__setitem__((0,0,2),.003)]
        for i,mutate in enumerate(attacks):
            a=deepcopy(original);mutate(a)
            with self.subTest(attack=i),self.assertRaises(ValueError):reconstruct_contact_channels(a,dt)

    def test_chunk_boundaries_do_not_change_history_or_force(self):
        a,dt=contact_fixture();one=reconstruct_contact_channels(a,dt,chunk_rows=1)
        all_rows=reconstruct_contact_channels(a,dt,chunk_rows=100)
        np.testing.assert_array_equal(one['independent_corrected_wrench'],all_rows['independent_corrected_wrench'])
        self.assertEqual(one['producer_projection'],all_rows['producer_projection'])

    def test_missing_matrix_never_qualifies_and_inventory_is_independent(self):
        self.assertEqual(len(SOURCES),21)
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);probe=root/'reports/probe';probe.mkdir(parents=True)
            result=assess_acquisition_probe(root,probe)
        self.assertFalse(result['raw_integrity_verified']);self.assertFalse(result['force_history_acquisition_qualified'])
        self.assertEqual(result['qualified_protocol_ids'],[])
        self.assertIn('error',result)


if __name__=='__main__':unittest.main()
