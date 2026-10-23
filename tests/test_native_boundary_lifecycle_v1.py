from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from labenv.native_boundary_lifecycle_v1 import DisabledUnusedAssay
from labenv.native_boundary_lifecycle_audit_v1 import audit,lifecycle_checks,SDK


def fixture():
    def state(epoch=1):return dict(epoch=epoch,ready=True,running=False,done=False,unresolved=None)
    initial=dict(step=0,active=[True,True],states=[state(),state()],completed_episode_count=0,
        reset_env_ids=[0,1],reward_pending_reset=[0,1],reward_ledger={},
        root_view_mass_kg=[.008,.008],root_view_inertia_kg_m2=[[1e-6,0.,0.,0.,1e-6,0.,0.,0.,1e-6]]*2,
        physical=dict(robot=[[0.,0.,.18,0.,0.,0.,1.],[16.,0.,.18,0.,0.,0.,1.]]),joints=[[0.]*12,[0.]*12])
    schedule=((2,2),(9,0),(0,0),(0,9),(0,0),(9,0),(0,0),(0,9),(0,0))
    episodes=[];steps=[];stream=[];actions=[];previous=initial;totals=[0.,0.]
    for index,command in enumerate(schedule):
        before=deepcopy(previous);after=deepcopy(before);after['step']+=8;after['reset_env_ids']=[];after['reward_pending_reset']=[]
        raw=dict(step=after['step'],step_before=before['step'],compute_count_delta=1,active_before=before['active'],actual_rewards=[],rows=[],integrity_errors=[])
        for world,code in enumerate(command):
            s=before['states'][world];terminal='unresolved'if s['done']or code==9 else None
            if code:
                row=dict(world=world,epoch=s['epoch'],code=code,status='refused'if code==2 else'stopped_unresolved',
                    observation=dict(ready_to_start=True,running=False))
                if code==2:row['reason']='another_physical_skill_is_active_or_episode_is_terminal'
                actions.append(row)
            if code==9:
                episodes.append(dict(id=world,epoch=s['epoch'],operational_success=False,
                    terminal_evaluation=dict(status='unresolved',scientifically_valid=None),completed_step=before['step'],
                    events=[dict(outcome='episode_started'),dict(outcome='stopped_unresolved')]))
                if s['epoch']==1:
                    after['states'][world]=state(2);after['reset_env_ids'].append(world);after['reward_pending_reset'].append(world)
                else:
                    after['states'][world].update(ready=False,running=False,done=True,unresolved=True);after['active'][world]=False
            cost=-.0001*8/240 if before['active'][world]else 0.
            components=dict(total=cost,terminal=0.,assay_cost=0.,time_cost=cost,duplicate=False)
            row=dict(world=world,epoch=s['epoch'],step=after['step'],dt_s=8/240,components=components,
                expected_reward=cost,actual_returned_reward=cost,
                terminal_assessment=dict(reward_class=terminal,measurement_valid=None,archive_custody_qualified=None))
            raw['rows'].append(row);raw['actual_rewards'].append(cost);totals[world]+=cost
            after['reward_ledger'][str(world)]=dict(epoch=s['epoch'],step=after['step'],assay_attempts=0,terminal=terminal,components=deepcopy(components))
        after['completed_episode_count']=len(episodes)
        steps.append(dict(action=list(command),before=before,after=after,returned_rewards=raw['actual_rewards'],
            terminated=[index in(1,5),index in(3,7)],truncated=[False,False]))
        stream.append(raw);previous=after
    resets=[];science=[];public=[]
    for ids in ([0,1],[0],[1]):
        others=[i for i in range(2)if i not in ids]
        resets.append(dict(worlds=ids,neighbor_state_and_jobs_unchanged=True,
            before=dict(robot=deepcopy(initial['physical']['robot'])),after=dict(robot=deepcopy(initial['physical']['robot']))))
        science.append(dict(worlds=ids,other_worlds=others,before=[dict(mass=None)]*2,after=[dict(mass=None)]*2,
            physics_step_before=0,physics_step_after=0))
        public.append(dict(worlds=ids,other_worlds=others,before=[dict(unresolved=None)]*2,after=[dict(unresolved=None)]*2))
    record=dict(num_envs=2,actual_decimation=8,physics_dt_s=1/240,environment_dt_s=8/240,initial_boundary=initial,boundary_steps=steps,
        completed_episodes=episodes,disabled_assay=dict(provider='DisabledUnusedAssay',calls=[],reset_worlds=[0,1,0,1],measurement_generated=False,scientific_response_available=False),
        instrument_batches=[],material_readbacks=[],scientific_actions=actions,resets=resets,reset_scientific_lineage=science,
        reset_public_control_lineage=public,training_reward_compute_count=9,training_reward_events=[],
        training_reward_sdk_audit=dict(steps=9,all_actual_returns_match=True,event_returns=[],world_totals=totals),
        training_reward_weights=dict(valid=1.,invalid=-1.,unresolved=0.,assay_attempt_cost=.01,physical_second_cost=.0001))
    # JSON round-trip matches actual immutable artifact key types and snapshots.
    return json.loads(json.dumps(record)),json.loads(json.dumps(stream))


class NativeBoundaryLifecycleTests(unittest.TestCase):
    def artifact_fixture(self,root):
        out=root/'reports/boundary';out.mkdir(parents=True)
        record,stream=fixture();raw=('\n'.join(json.dumps(row)for row in stream)+'\n').encode()
        (out/'training-rewards.jsonl').write_bytes(raw)
        record['training_reward_sdk_audit']['step_returns_artifact']=dict(path='training-rewards.jsonl',sha256=hashlib.sha256(raw).hexdigest(),rows=9)
        record.update(schema_version='native-boundary-lifecycle-execution-1',status='completed',
            environment_class='IsaacLabArenaManagerBasedRLEnv',action_terms=['laboratory'],reward_terms=['experiment_utility'],
            physics_stepper='upstream_ManagerBasedRLEnv.step_only',cached_result_replay_used=False,scientific_assay_enabled=False,
            gpu_lease=dict(path=str(root/'reports/.lab-gpu-owner.lock'),holder_pid=100))
        required=('labenv/__init__.py','integrations/arena/qualify_native_boundary_lifecycle_v1.py',
            'labenv/native_boundary_lifecycle_v1.py','labenv/native_boundary_lifecycle_audit_v1.py',
            'integrations/arena/furnished_interactive_workflow_v3.py','integrations/arena/furnished_workflow_core_v2.py',
            'integrations/arena/furnished_workflow_scene_v4.py','integrations/arena/native_reward_terms_v1.py','labenv/native_reward_contract_v1.py')
        sources={};sdk={}
        for names,kind,target in ((required,'sources',sources),(SDK.values(),'sdk',sdk)):
            for name in names:
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('fixture source bytes\n')
                copied=out/kind/name;copied.parent.mkdir(parents=True,exist_ok=True);copied.write_bytes(path.read_bytes())
                target[name]=hashlib.sha256(path.read_bytes()).hexdigest()
        record['actual_sdk_sources']={module:dict(path=name,sha256=sdk[name])for module,name in SDK.items()}
        frozen={}
        for name in('manager-room.usdc','network.json','backend.json','plan.json'):
            (out/name).write_text('{}\n');frozen[name]=hashlib.sha256((out/name).read_bytes()).hexdigest()
        admission=dict(schema_version='native-boundary-lifecycle-1',num_envs=2,epochs_per_world=2,
            schedule=[list(v)for v in((2,2),(9,0),(0,0),(0,9),(0,0),(9,0),(0,0),(0,9),(0,0))],
            scientific_assay_enabled=False,source_sha256=sources,sdk_sha256=sdk,frozen_input_sha256=frozen,
            configuration_entrypoint='integrations/arena/furnished_interactive_workflow_v3.py')
        owner=dict(status='exited',returncode=0,stopped=True,owned_pid=100,owned_start_ticks=200,
            command=[str(root/'vendor/IsaacLab-Arena/.venv/bin/python'),'-X','faulthandler','-u',
                str(root/'integrations/arena/qualify_native_boundary_lifecycle_v1.py'),'--worker','--output',str(out)])
        (out/'worker').mkdir()
        for name,value in [('admission.json',admission),('execution.json',record),('worker/owner.json',owner)]:
            (out/name).write_text(json.dumps(value))
        return out

    def test_independent_unresolved_clock_cost_and_selected_reset_schedule(self):
        record,stream=fixture();checks=lifecycle_checks(record,stream)
        self.assertTrue(all(row['passed']for row in checks),[r for r in checks if not r['passed']])
        self.assertEqual(stream[-1]['actual_rewards'],[0.,0.])

    def test_no_fake_provider_can_generate_an_assay(self):
        provider=DisabledUnusedAssay();provider.reset(0)
        for method in (provider.handle,provider.solve):
            with self.assertRaises(RuntimeError):method()
        self.assertEqual(len(provider.report()['calls']),2)
        self.assertFalse(provider.report()['measurement_generated'])

    def test_positive_reward_or_inactive_time_cost_cannot_inherit_integrity(self):
        for kind in ('positive','inactive','hidden_assay','wrong_provider_reset'):
            record,stream=fixture()
            if kind=='positive':stream[1]['rows'][0]['actual_returned_reward']=1.
            if kind=='inactive':stream[-1]['rows'][0]['components']['time_cost']=-.01
            if kind=='hidden_assay':record['disabled_assay']['calls']=[dict(operation='solve')]
            if kind=='wrong_provider_reset':record['disabled_assay']['reset_worlds']=[0,1,0,0]
            with self.subTest(kind=kind):self.assertFalse(all(r['passed']for r in lifecycle_checks(record,stream)))

    def test_neighbor_reset_corruption_and_same_epoch_reuse_are_rejected(self):
        for kind in ('neighbor','epoch','hidden_step','missing_reset'):
            record,stream=fixture()
            if kind=='neighbor':record['resets'][1]['after']['robot'][1][0]+=1.
            if kind=='epoch':record['boundary_steps'][1]['after']['states'][0]['epoch']=1
            if kind=='hidden_step':record['reset_scientific_lineage'][1]['physics_step_after']=8
            if kind=='missing_reset':record['reset_public_control_lineage'].pop()
            with self.subTest(kind=kind):self.assertFalse(all(r['passed']for r in lifecycle_checks(record,stream)))

    def test_dropped_return_wrong_dt_or_forced_success_are_rejected(self):
        for kind in ('missing','clock','success','refusal'):
            record,stream=fixture()
            if kind=='missing':stream.pop()
            if kind=='clock':stream[0]['rows'][0]['dt_s']=1/240
            if kind=='success':record['completed_episodes'][0]['terminal_evaluation']['scientifically_valid']=True
            if kind=='refusal':record['scientific_actions'][0]['status']='delivery_started'
            with self.subTest(kind=kind):self.assertFalse(all(r['passed']for r in lifecycle_checks(record,stream)))

    def test_full_assessment_binds_actual_sdk_interface_and_terminal_owner(self):
        for mutation in(None,'sdk','argv','interface'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory()as name:
                root=Path(name);out=self.artifact_fixture(root)
                if mutation=='argv':
                    path=out/'worker/owner.json';value=json.loads(path.read_text());value['command'][-1]+='-other';path.write_text(json.dumps(value))
                elif mutation:
                    path=out/'execution.json';value=json.loads(path.read_text())
                    if mutation=='sdk':value['actual_sdk_sources'][next(iter(SDK))]['path']='unrelated.py'
                    else:value['reward_terms']=[]
                    path.write_text(json.dumps(value))
                result=audit(out,root)
                self.assertEqual(result['native_boundary_reward_lifecycle_qualified'],mutation is None,result)
                self.assertFalse(result['native_complete_bounded_workflow_qualified'])
                self.assertFalse(result['rl_training_qualified'])

    def test_copied_source_symlink_cannot_stand_in_for_retained_source(self):
        with tempfile.TemporaryDirectory()as name:
            root=Path(name);out=self.artifact_fixture(root)
            copied=out/'sources/labenv/__init__.py';copied.unlink();copied.symlink_to(root/'labenv/__init__.py')
            result=audit(out,root)
            self.assertFalse(result['native_boundary_reward_lifecycle_qualified'])
            self.assertFalse(result['actual_sdk_reward_returns_qualified'])


if __name__=='__main__':unittest.main()
