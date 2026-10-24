"""Synthetic complete wrapper fixtures; provenance mocks are explicitly test-only.

These tests run the real physical-prefix/body/scene/actor/delivery checks. The
external qualified-reference and actual-model transports are mocked, so a passing
fixture is never evidence of native execution, model inference or source fidelity.
"""
from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import integrations.arena.native_source_scientist_audit_v1 as module
from labenv.native_source_episode_assessment_v1 import digest,DOMAIN,KIND
from labenv.scientific_skill_actor_v2 import source_contract
from test_native_source_run_assessment_v2 import NETWORK, actor_fixture


class SourceScientistWrapperTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.output=self.root/'reports/model';self.output.mkdir(parents=True)
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.make()
    def write(self,name,data):
        path=self.output/name;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(data,allow_nan=False)+'\n');return path
    def original(self,name,raw=b'test-only'): 
        path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);return path
    def make(self):
        specimens=dict(schema_version='native-specimens-1',specimens=[dict(id='candidate-A',mass_kg=.003,compression={'fixture':True})])
        contract=dict(schema_version='native-recorded-specimen-contract-1',measurement_kind=KIND,native_specimens=deepcopy(specimens),
            private_evaluator_input=True,native_elastic_assay_qualified=False,masses_kg=[.003],inertias_kg_m2=[module.inertia(.003)],
            bindings=[dict(source_member='original/curve.csv')])
        self.write('specimens.json',specimens);self.write('original-specimens.json',specimens)
        self.write('source-prerequisites/report/specimens.json',specimens)
        self.write('source-contract-input.json',contract);self.write('recorded-source-contract.json',contract)
        self.write('specimen-selection.json',dict(schema_version='native-source-model-selection-1',selected_specimen_id='candidate-A',
            original_sha256=digest(self.output/'original-specimens.json'),selected_sha256=digest(self.output/'specimens.json')))
        self.prerequisite=dict(schema_version='test-only-mocked-reference',original_sha256={},copied_sha256={},report='reports/reference',owner_record='reports/owner/launch.json')
        self.write('source-prerequisite.json',self.prerequisite)
        network=deepcopy(NETWORK);network['contact_partners']=['FixtureBench'];network['room']=dict(process_limits='explicit recorded-source rigid handling only')
        self.write('network.json',network);self.write('source-network.json',network)
        self.write('source-scene-adjustments.json',{});self.write('backend.json',{})
        self.write('plan.json',dict(schema_version='native-source-scientific-plan-1',commands=[dict(action='accept_result')]))
        self.write('task.json',source_contract())
        (self.output/'source-room.usdc').write_bytes(b'NO_USD_TEST_FIXTURE');(self.output/'manager-room.usdc').write_bytes(b'NO_USD_TEST_FIXTURE')
        archive=self.root/'.cache/datasets/CrossedBarrel.zip';archive.parent.mkdir(parents=True)
        with zipfile.ZipFile(archive,'w')as z:
            z.writestr('parameterspace.csv',b'hand-authored');z.writestr('original/curve.csv',b'not a physical curve')
        self.stack.enter_context(patch.object(module,'ARCHIVE_SHA256',digest(archive)))
        members=[]
        with zipfile.ZipFile(archive)as z:
            for name in z.namelist():
                path=self.output/'published-inputs'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(z.read(name))
                members.append(dict(archive_member=name,copied_path=str(path.relative_to(self.output)),sha256=digest(path)))
        self.write('published-inputs.json',dict(archive_sha256=digest(archive),members=members))
        self.controls=dict(bounded_controls_qualified=True,complete_mobile_workflow_qualified=False,prerequisites={})
        quals=[]
        for i in range(2):
            path=self.original(f'reports/control{i}/qualification.json');copied=self.output/f'controls/{i}.json'
            copied.parent.mkdir(exist_ok=True);copied.write_bytes(path.read_bytes())
            self.controls['prerequisites'][str(i)]=dict(source_folder=f'reports/control{i}',artifacts=[dict(original_path=str(path.relative_to(self.root)),copied_path=str(copied.relative_to(self.output)))])
            quals.append(dict(path=str(path.relative_to(self.root)),sha256=digest(path)))
        self.write('control-prerequisites.json',self.controls)
        fixture=actor_fixture(self.output,[9],terminal=True);actor,events,actions,buffers,clocks=fixture
        self.write('actor.json',actor)
        completed=dict(id=0,epoch=1,events=events,completed_step=0,operational_success=False,
            terminal_evaluation=dict(status='unresolved',scientifically_valid=None))
        cleared=dict(mass=None,assay=None,assay_job_id=None,support_revision=0,accepted=False,
            scientific_valid=False,evaluation=None,loaded_station='preparation')
        public={k:None for k in ('awaiting_action','last_action_result','active_scientific_operation','last_physical_completion','unresolved')}
        self.record=dict(status='completed',num_envs=1,control_mode='actual_local_model',physics_started=True,
            environment_class='IsaacLabArenaManagerBasedRLEnv',action_terms=['laboratory'],reward_terms=[],physics_dt_s=1/240,decimation=8,
            physics_stepper='upstream_ManagerBasedRLEnv.step_only',cached_result_replay_used=False,physics_step_start=0,physics_step_end=8,
            gpu_lease=dict(path=str(self.root/'reports/.lab-gpu-owner.lock'),holder_pid=123),
            clock_policy='decision_boundary_hold',source_kind='recorded_data',published_compression_retrieval=True,
            new_physical_material_measurements=0,native_elastic_assay_qualified=False,new_material_response=False,
            training_reward_enabled=False,learned_policy=False,model_selected_recovery=False,empirical_fidelity=False,material_readbacks=[],
            manager_room_sha256=digest(self.output/'manager-room.usdc'),recorded_specimen_contract=contract,specimens=specimens,
            native_source_dynamics=dict(provisioned_before_workflow_construction=True,native_stage_meters_per_unit=1.,
                native_collision_proxy='USD unit cube with declared meter scales',actual_body_mass_kg=[.003],
                actual_body_inertia_kg_m2=[module.inertia(.003)],actual_handling_dimensions_m=[[.035,.03,.04]],
                actual_center_of_mass_and_principal_axes_pose_m_xyzw=[[0,0,0,0,0,0,1]],sdk_sources={}),
            body_readbacks={name:dict(step=step,mass_kg=[.003],inertia_kg_m2=[module.inertia(.003)])for name,step in [('before',0),('after',8)]},
            recorded_specimen_property_readbacks=[dict(stage=stage,actual_body_mass_kg=[.003],actual_body_inertia_kg_m2=[module.inertia(.003)])for stage in ['construction','reset-world-0']],
            completed_episodes=[completed],worlds=[dict(id=0,epoch=2,events=[])],metrics=dict(num_episodes=1,success_rate=0.),
            scientific_actions=actions,native_source_action_buffers=buffers,model_delivery_clocks=clocks,policy_starts=[],
            instrument_batches=[],recorded_loading_readbacks=[],recorded_instrument_readbacks=[],
            resets=[dict(worlds=[0],other_worlds=[],neighbor_state_and_jobs_unchanged=True)],
            native_scene_registration=dict(monitored_body_sensor_names=[f'obstacle_contact_{i}' for i in range(19)],
                monitored_robot_bodies=[str(i) for i in range(19)],monitored_contact_partners=['FixtureBench'],
                actuator_entities=['compression_crosshead','compression_guard'],
                actuator_bodies=[dict(world=0,entity=name,kinematic_rigid_body=True)for name in ('compression_crosshead','compression_guard')]),
            reset_scientific_lineage=[dict(worlds=[0],other_worlds=[],before=[cleared],after=[cleared],physics_step_before=0,physics_step_after=0)],
            reset_public_control_lineage=[dict(worlds=[0],other_worlds=[],before=[public],after=[public])],peak_workstation_contact_N=[0.])
        self.write('trajectories.json',[])
        sources={}
        for name in sorted(module.REQUIRED_SOURCES):
            path=self.original(name);copied=self.output/'sources'/name;copied.parent.mkdir(parents=True,exist_ok=True);copied.write_bytes(path.read_bytes());sources[name]=digest(path)
        sdk={}
        for name in module.SDK.values():
            path=self.original(name);copied=self.output/'sdk'/name;copied.parent.mkdir(parents=True,exist_ok=True);copied.write_bytes(path.read_bytes());sdk[name]=digest(path)
        self.record['actual_sdk_sources']={k:dict(path=v,sha256=sdk[v])for k,v in module.SDK.items()}
        runtime=dict(model='TEST-NOT-ACTUAL-MODEL',revision='test',source_sha256={},libraries={})
        for name in ('runtime.json','ready-proof.json','preparation.json'):
            self.write('model-service/'+name,runtime if name=='runtime.json'else{})
            self.write('model-wire/'+name,runtime if name=='runtime.json'else{})
        self.service='reports/test-service'
        self.worker=dict(command=[str(self.root/'vendor/IsaacLab-Arena/.venv/bin/python'),'-X','faulthandler','-u',str(self.root/module.ENTRY),
            '--worker','--output',str(self.output),'--model-service',str(self.root/self.service)],status='exited',returncode=0,stopped=True,owned_pid=123,owned_start_ticks=100)
        self.write('worker/owner.json',self.worker);self.write('execution.json',self.record)
        # Every declared input is immutable before output artifacts are assessed.
        required=['manager-room.usdc','source-room.usdc','source-network.json','source-scene-adjustments.json','network.json','backend.json',
            'plan.json','task.json','specimens.json','original-specimens.json','specimen-selection.json','source-contract-input.json',
            'source-prerequisite.json','published-inputs.json','control-prerequisites.json',
            'model-service/runtime.json','model-service/ready-proof.json','model-service/preparation.json']
        self.admission=dict(schema_version='native-source-model-admission-1',num_envs=1,episodes_per_world=1,control_mode='actual_local_model',
            training_reward_enabled=False,native_elastic_assay_qualified=False,new_material_response=False,model_selected_recovery=False,
            reference_scientific_sequence_used=False,model_actor=True,worker_entrypoint=module.ENTRY,policy_entrypoint=module.POLICY,
            clock_policy='decision_boundary_hold',max_decisions=14,max_tokens_per_decision=64,expected_decimation=8,expected_physics_dt_s=1/240,
            configuration_entrypoint='integrations/arena/furnished_source_workflow_v1.py',measurement_domain=source_contract()['measurement_domain'],
            source_sha256=sources,native_source_registry=[],sdk_sha256=sdk,frozen_input_sha256={n:digest(self.output/n)for n in required},
            external_input_sha256={},source_prerequisite=self.prerequisite,selected_specimen_id='candidate-A',control_prerequisites=self.controls,
            required_qualification_inputs=quals,declared_owner_dependencies=[],model_service=self.service)
        self.write('admission.json',self.admission)
        self.stack.enter_context(patch.object(module,'verify_source_prerequisite',return_value=self.prerequisite))
        self.stack.enter_context(patch('labenv.native_control_prerequisites_v1.verify_control_prerequisites',return_value=self.controls))
        self.stack.enter_context(patch.object(module,'audit_wire',return_value=dict(execution_integrity_passed=True,input_sha256={})))
        self.stack.enter_context(patch.object(module,'token_checks',return_value=[dict(name='TEST_ONLY_MOCKED_TRANSPORT',passed=True)]))
    def audit(self):return module.audit(self.output,self.root,token_folder=self.output/'token-review')
    def test_complete_wrapper_allows_true_ready_abstention_without_promoting_science_or_outer_owner(self):
        result=self.audit();self.assertTrue(result['execution_integrity_passed'],result.get('error'))
        self.assertEqual(result['outcome'],'unresolved_agent');self.assertTrue(result['actual_model_abstention'])
        self.assertFalse(result['native_source_model_workflow_qualified']);self.assertFalse(result['terminal_supervisor_qualified'])
        self.assertFalse(result['neighboring_world_reset_isolation_qualified']);self.assertFalse(result['native_elastic_assay_qualified'])
    def test_body_neutral_reward_source_selection_and_actual_clock_attacks_fail_entire_assessment(self):
        for attack in ('mass','inertia','reward','decimation','clock','sensor','source_selection','metrics'):
            bad=deepcopy(self.record)
            if attack=='mass':bad['body_readbacks']['after']['mass_kg']=[.002]
            elif attack=='inertia':bad['native_source_dynamics']['actual_body_inertia_kg_m2'][0][0]*=2
            elif attack=='reward':bad['reward_terms']=['hidden_training_oracle']
            elif attack=='decimation':bad['decimation']=16
            elif attack=='clock':bad['model_delivery_clocks'][0]['actual_acknowledgment_step']=0
            elif attack=='sensor':bad['native_scene_registration']['monitored_body_sensor_names'].pop()
            elif attack=='source_selection':bad['recorded_specimen_contract']['native_specimens']['specimens'][0]['id']='unqualified-record'
            else:bad['metrics']['success_rate']=1.
            self.write('execution.json',bad)
            with self.subTest(attack=attack):
                result=self.audit();self.assertFalse(result['execution_integrity_passed'])
                self.assertTrue(all(v is False for k,v in result.items()if k.endswith('_qualified')))
        self.write('execution.json',self.record)
    def test_coordinated_critical_gate_source_omission_is_rejected(self):
        for name in ('labenv/quantized_cpu_inference.py','labenv/native_token_assessment.py','scripts/qualify_native_token_integrity.py',
                     'labenv/native_source_prerequisite_v1.py','integrations/arena/native_source_workflow_audit_v1.py'):
            bad=deepcopy(self.admission);bad['source_sha256'].pop(name)
            copied=self.output/'sources'/name;raw=copied.read_bytes();copied.unlink();self.write('admission.json',bad)
            with self.subTest(source=name):self.assertFalse(self.audit()['execution_integrity_passed'])
            copied.write_bytes(raw)
        self.write('admission.json',self.admission)

    def test_missing_model_calls_or_token_verification_never_qualifies_a_native_interface(self):
        actor=json.loads((self.output/'actor.json').read_bytes());actor['calls']=[];self.write('actor.json',actor)
        self.assertFalse(self.audit()['execution_integrity_passed'])
    def test_omitted_actual_delivery_suffix_is_rejected_even_if_completed_episode_is_retained(self):
        bad=deepcopy(self.record);bad['native_source_action_buffers']=[];self.write('execution.json',bad)
        self.assertFalse(self.audit()['execution_integrity_passed'])


if __name__=='__main__':unittest.main()
