"""Independent hand-authored evidence fixtures; no native run qualification."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labenv.native_source_episode_assessment_v1 import acquired_mass,source_observation,assess_episode,digest,DOMAIN,KIND
from integrations.arena.native_source_workflow_audit_v1 import audit,scene_and_reset_checks


def mass_fixture():
    samples=[dict(step=i*8,position_m=[0.,0.,1.],force_N=.07848,finger_force_N=0.,solver_speed_m_s=.01,enabled=True)for i in range(16)]
    return dict(step=120,mass_kg=.008,acquisition_inputs=samples,accepted_force_window_N=[.07848]*15,
        quality=dict(robot_clear=True,finger_force_N=0.,sample_position_m=[0.,0.,1.],observed_linear_speed_m_s=0.,
            solver_linear_speed_m_s=.01,sampling_hz=30,required_stable_samples=15,stable_samples=15,
            force_span_fraction=0.,max_force_span_fraction=.02,motion_speed_limit_m_s=.001))


def episode_fixture():
    """Pure event chronology fixture; source parsing is tested separately."""
    events=[]
    def event(step,outcome,**values):
        events.append(dict(world=0,epoch=2,step=step,outcome=outcome,**values))
    network=dict(transfer=dict(destination='balance'),stations=[dict(id='balance',sample_position_m=[0.,0.,1.]),
        dict(id='compression',sample_position_m=[1.,0.,1.]),dict(id='archive',sample_position_m=[2.,0.,1.])],
        spatial_instrument=dict(station='compression',archive_station='archive',open_crosshead_z_m=1.3),
        compression_guard=dict(closed_z_m=1.1,open_z_m=1.4))
    def transfer(start,station):
        event(start,'bilateral_grasp',finger_forces_N=[.1,.1]);event(start+8,'lift_verified',measured_lift_m=.08)
        target=next(s['sample_position_m']for s in network['stations']if s['id']==station)
        event(start+16,'verified_deposit',station=station,error_m=0.,support_force_N=.07848,finger_contact_N=0.,sample_position_m=target)
    def mass(start,revision):
        row=mass_fixture();row['step']+=start
        for sample in row['acquisition_inputs']:sample['step']+=start
        step=row.pop('step');event(step,'mass',revision=revision,**row)
    transfer(0,'balance');mass(40,0)
    initial=[0.,0.,.5,0.,0.,0.,1.];target=[0.,0.,.47,0.,0.,0.,1.]
    event(200,'support_withdrawal_started',revision=1,contract='native-support-absolute-1',travel_m=.03,
        episode_initial_pose_m_xyzw=initial,start_pose_m_xyzw=initial,target_pose_m_xyzw=target,
        status='motion_required',invalidates_measurements=True)
    event(440,'support_withdrawal_completed',revision=1,observed_pose_m_xyzw=target,external_support_force_N=0.)
    mass(480,1);transfer(640,'compression')
    event(680,'recorded_loading_observation',robot_clear=True,pad_contact_N=.07848,finger_contact_N=0.,position_error_m=0.)
    job='world-0-epoch-2-job-1';parameters={'fixture':'source binding tested independently'}
    event(1160,'recorded_guard_closed',phase='guard_closed',job_id=None,
        guard_pose_m_xyzw=[0.,0.,1.1,0.,0.,0.,1.],crosshead_pose_m_xyzw=[0.,0.,1.3,0.,0.,0.,1.])
    event(1160,'assay_submitted',job_id=job,parameters=parameters,measurement_kind=KIND,source_kind='recorded_data')
    event(1200,'recorded_source_result_observed',job_id=job)
    event(1680,'recorded_guard_opened',phase='guard_open',job_id=job,
        guard_pose_m_xyzw=[0.,0.,1.4,0.,0.,0.,1.],crosshead_pose_m_xyzw=[0.,0.,1.3,0.,0.,0.,1.])
    event(1680,'assay',job_id=job,result=dict(acquisition_parameters=parameters))
    event(1700,'result_accepted',mass_kg=.008,energy_J=1.5,revision=1,measurement_domain=DOMAIN,source_kind='recorded_data')
    transfer(1720,'archive');event(1760,'workflow_complete',archive_station='archive')
    evaluation=dict(scientifically_valid=True,measurement_domain=DOMAIN,source_kind='recorded_data',source_binding_verified=True,
        job_id=job,specimen_id='fixture-8',revision=1,new_material_response=False,true_body_mass_kg=.008,measured_mass_kg=.008,
        relative_mass_error=0.,author_reported_energy_J=1.5,accepted_score_J_per_kg=187.5)
    episode=dict(id=0,epoch=2,events=events,terminal_evaluation=evaluation,completed_step=1760,
        final_sample_position_m=[2.,0.,1.],operational_success=True)
    source=dict(job_id=job,source_mass_kg=.008,actual_loaded_body_mass_kg=.008,author_reported_energy_J=1.5)
    return episode,network,source


class NativeSourceWorkflowAuditTests(unittest.TestCase):
    def test_native_registration_and_selected_reset_clear_only_owned_scientific_lineage(self):
        cleared=dict(mass=None,assay=None,assay_job_id=None,support_revision=0,accepted=False,
            scientific_valid=False,evaluation=None,loaded_station='preparation')
        prior={**cleared,'mass':.003,'accepted':True,'evaluation':{'scientifically_valid':True}}
        network=dict(contact_partners=['Bench'],transfer=dict(source='preparation'))
        record=dict(num_envs=2,native_scene_registration=dict(
            monitored_body_sensor_names=[f'obstacle_contact_{i}'for i in range(19)],
            monitored_robot_bodies=[str(i)for i in range(19)],monitored_contact_partners=['Bench'],
            actuator_entities=['compression_crosshead','compression_guard'],
            actuator_bodies=[dict(world=i,entity=name,kinematic_rigid_body=True)for i in range(2)
                for name in('compression_crosshead','compression_guard')]),
            reset_scientific_lineage=[dict(worlds=[0],other_worlds=[1],before=deepcopy([prior,prior]),after=deepcopy([cleared,prior]),
                physics_step_before=16,physics_step_after=16)])
        self.assertTrue(all(scene_and_reset_checks(record,network).values()))
        for kind in('neighbor','selected','clock','actuator','sensor'):
            bad=deepcopy(record);row=bad['reset_scientific_lineage'][0]
            if kind=='neighbor':row['after'][1]['mass']=None
            elif kind=='selected':row['after'][0]['evaluation']={'scientifically_valid':True}
            elif kind=='clock':row['physics_step_after']+=1
            elif kind=='actuator':bad['native_scene_registration']['actuator_bodies'][0]['world']=1
            else:bad['native_scene_registration']['monitored_body_sensor_names'].pop()
            with self.subTest(kind=kind):self.assertFalse(all(scene_and_reset_checks(bad,network).values()))

    def test_episode_scientific_arithmetic_and_real_intervention_chronology_are_independent(self):
        episode,network,source=episode_fixture()
        with patch('labenv.native_source_episode_assessment_v1.source_observation',return_value=source):
            result=assess_episode(episode,network,dict(id='fixture-8'),Path('.'),Path('.'),digest)
            self.assertTrue(result['scientifically_valid']);self.assertEqual(result['custody_transfers'],3)
            self.assertAlmostEqual(result['accepted_score_J_per_kg'],187.5)
            for kind in('stale_revision','mass_score','archive','support_endpoint','source_clock','custody'):
                altered=deepcopy(episode)
                lookup=lambda name:next(e for e in altered['events']if e['outcome']==name)
                if kind=='stale_revision':lookup('result_accepted')['revision']=0
                elif kind=='mass_score':altered['terminal_evaluation']['accepted_score_J_per_kg']=200.
                elif kind=='archive':altered['final_sample_position_m']=[0.,0.,1.]
                elif kind=='support_endpoint':lookup('support_withdrawal_completed')['observed_pose_m_xyzw'][2]=.49
                elif kind=='source_clock':lookup('recorded_guard_closed')['step']=1000
                else:lookup('verified_deposit')['finger_contact_N']=.01
                with self.subTest(kind=kind),self.assertRaises(ValueError):assess_episode(altered,network,dict(id='fixture-8'),Path('.'),Path('.'),digest)

    def test_mass_is_independent_force_window_and_solver_speed_is_not_motion_gate(self):
        result=acquired_mass(mass_fixture())
        self.assertAlmostEqual(result['mass_kg'],.008)
        self.assertEqual(result['actual_balance_samples'],16)
        self.assertTrue(result['currentness_is_not_accuracy'])

    def test_rehashed_mass_mean_contiguity_finger_motion_or_quality_changes_are_refused(self):
        original=mass_fixture()
        attacks=[lambda x:x.__setitem__('mass_kg',.007),
            lambda x:x['accepted_force_window_N'].__setitem__(0,.07),
            lambda x:x['acquisition_inputs'][7].__setitem__('step',57),
            lambda x:x['acquisition_inputs'][9].__setitem__('finger_force_N',.01),
            lambda x:x['acquisition_inputs'][8].__setitem__('position_m',[.01,0.,1.]),
            lambda x:x['quality'].__setitem__('force_span_fraction',.01),
            lambda x:x['acquisition_inputs'].append({**x['acquisition_inputs'][-1],'step':128})]
        for i,mutate in enumerate(attacks):
            x=deepcopy(original);mutate(x)
            with self.subTest(attack=i),self.assertRaises(ValueError):acquired_mass(x)

    def test_disabled_prefix_is_retained_and_does_not_count_as_stable_evidence(self):
        x=mass_fixture();prefix=[{**x['acquisition_inputs'][0],'step':i*8,'enabled':False}for i in range(3)]
        for row in x['acquisition_inputs']:row['step']+=24
        x['acquisition_inputs']=prefix+x['acquisition_inputs'];x['step']+=24
        # First enabled sample has a previous disabled pose and is itself the
        # first stable force. The old16sample suffix would then overrun the
        # first accepted window and must be refused rather than silently trimmed.
        with self.assertRaises(ValueError):acquired_mass(x)
        x['acquisition_inputs'].pop();x['step']-=8
        self.assertAlmostEqual(acquired_mass(x)['mass_kg'],.008)

    def source_fixture(self,root):
        from tests.test_native_recorded_compression_v1 import NativeRecordedCompressionTests
        from labenv.native_recorded_compression_v1 import source_specimen_contract,retrieve_recorded_batch
        fixture=NativeRecordedCompressionTests();self.addCleanup(fixture.doCleanups)
        specimens=fixture.fixture(root);contract=source_specimen_contract(specimens)
        output=root/'report';output.mkdir()
        observation=retrieve_recorded_batch([fixture.parameters(specimens)],contract,output/'batch',artifact_root=output)[0]
        archive=root/'.cache/datasets/CrossedBarrel.zip';archive.parent.mkdir(parents=True)
        archive.write_bytes((root/'hand-authored.zip').read_bytes())
        return observation,specimens['specimens'][0],output,archive

    def test_source_units_energy_mass_and_full_record_are_rederived_from_csv(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);observation,specimen,output,archive=self.source_fixture(root)
            table=output/observation['source_parameters_artifact']['path']
            with patch('labenv.native_source_episode_assessment_v1.ARCHIVE_SHA256',digest(archive)),patch('labenv.native_source_episode_assessment_v1.PARAMETERS_SHA256',digest(table)):
                result=source_observation(observation,specimen,0,2,'world-0-epoch-2-job-1',output,root,digest)
                self.assertEqual(result['author_reported_energy_J'],1.5)
                self.assertEqual(result['source_mass_kg'],.008)
                self.assertEqual(result['new_physical_material_measurements'],0)
                self.assertFalse(result['native_elastic_assay_qualified'])

    def test_rehashed_record_mass_units_curve_and_domain_substitution_are_refused(self):
        for kind in('energy','mass','units','curve','domain','world','private_record'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory()as tmp:
                root=Path(tmp);observation,specimen,output,archive=self.source_fixture(root)
                table=output/observation['source_parameters_artifact']['path']
                with patch('labenv.native_source_episode_assessment_v1.ARCHIVE_SHA256',digest(archive)),patch('labenv.native_source_episode_assessment_v1.PARAMETERS_SHA256',digest(table)):
                    if kind=='energy':observation['author_reported_energy_J']=2.
                    elif kind=='mass':observation['recorded_mass_kg']=.009
                    elif kind=='units':observation['curve_artifact']['raw_units']=['s','m','N']
                    elif kind=='domain':observation['measurement_kind']='elastic-strain-energy'
                    elif kind=='world':observation['world']=1
                    else:
                        key='curve_artifact'if kind=='curve'else'source_result_artifact';path=output/observation[key]['path']
                        if kind=='curve':path.write_bytes(path.read_bytes()+b'3,3,.003\n')
                        else:
                            record=json.loads(path.read_bytes());record['source_parameters']['mass']='9';path.write_text(json.dumps(record))
                        observation[key]['sha256']=digest(path)
                    with self.assertRaises(ValueError):source_observation(observation,specimen,0,2,'world-0-epoch-2-job-1',output,root,digest)

    def test_missing_runtime_or_archived_evidence_masks_every_qualification(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);folder=root/'reports/run';folder.mkdir(parents=True)
            result=audit(folder,root)
        self.assertEqual(result['status'],'failed_checks')
        self.assertTrue(all(value is False for key,value in result.items()if key.endswith('_qualified')))
        self.assertFalse(result['new_material_response'])


if __name__=='__main__':unittest.main()
