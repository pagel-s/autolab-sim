"""Independent bounded lifecycle oracle; no provider/scientific success claim."""
import hashlib
import json
import math
from pathlib import Path

SCHEDULE = ((2, 2), (9, 0), (0, 0), (0, 9), (0, 0), (9, 0), (0, 0), (0, 9), (0, 0))
SDK = dict(zip((
    'isaaclab_arena.environments.isaaclab_arena_manager_based_env',
    'isaaclab_arena.environments.arena_env_builder',
    'isaaclab_arena.evaluation.policy_runner','isaaclab.envs.manager_based_rl_env'),(
    'vendor/IsaacLab-Arena/isaaclab_arena/environments/isaaclab_arena_manager_based_env.py',
    'vendor/IsaacLab-Arena/isaaclab_arena/environments/arena_env_builder.py',
    'vendor/IsaacLab-Arena/isaaclab_arena/evaluation/policy_runner.py',
    'vendor/IsaacLab-Arena/submodules/IsaacLab/source/isaaclab/isaaclab/envs/manager_based_rl_env.py')))


def close(a,b):
    return type(a) in (int,float) and math.isfinite(a) and math.isclose(a,b,rel_tol=1e-6,abs_tol=1e-9)


def lifecycle_checks(record, stream):
    """Recompute each clock cost, unresolved termination, selected reset and epoch."""
    checks=[]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    try:
        steps=record['boundary_steps'];initial=record['initial_boundary'];episodes=record['completed_episodes']
        check('exact_engineering_schedule_and_nine_actual_steps',len(steps)==len(stream)==9
            and [row['action'] for row in steps]==[list(v)for v in SCHEDULE]
            and record['num_envs']==2 and record['actual_decimation']==8
            and record['physics_dt_s']==1/240 and record['environment_dt_s']==8/240)
        check('two_real_worlds_begin_ready_in_epoch_one',initial['active']==[True,True]
            and [s['epoch']for s in initial['states']]==[1,1]
            and all(s['ready']and not s['running']and not s['done']for s in initial['states']))
        check('four_explicit_unresolved_episodes_not_scientific_success',len(episodes)==4
            and {(e['id'],e['epoch'])for e in episodes}=={(0,1),(0,2),(1,1),(1,2)}
            and all(e['operational_success']is False and e['terminal_evaluation']==dict(status='unresolved',scientifically_valid=None)
                and [v['outcome']for v in e['events']]==['episode_started','stopped_unresolved']for e in episodes))
        catalog={(e['id'],e['epoch']):e for e in episodes}
        check('disabled_assay_never_invoked_or_replaced',record['disabled_assay']['provider']=='DisabledUnusedAssay'
            and record['disabled_assay']['calls']==[]and record['disabled_assay']['measurement_generated']is False
            and record['disabled_assay']['scientific_response_available']is False
            and record['disabled_assay']['reset_worlds']==[0,1,0,1]
            and record.get('instrument_batches')==[]and record.get('material_readbacks')==[])
        commands=record['scientific_actions']
        check('every_nonidle_command_is_the_declared_refusal_or_explicit_stop',
            [(r['world'],r['epoch'],r['code'],r['status'])for r in commands]==[
                (0,1,2,'refused'),(1,1,2,'refused'),(0,1,9,'stopped_unresolved'),
                (1,1,9,'stopped_unresolved'),(0,2,9,'stopped_unresolved'),(1,2,9,'stopped_unresolved')]
            and all(r['observation']['ready_to_start']is True and r['observation']['running']is False for r in commands)
            and all(r.get('reason')=='another_physical_skill_is_active_or_episode_is_terminal'for r in commands[:2]))
        previous=initial;totals=[0.,0.];expected_epochs=[[1,1],[2,1],[2,1],[2,2],[2,2],[2,2],[2,2],[2,2],[2,2]]
        expected_active=[[True,True]]*5+[[False,True]]*2+[[False,False]]*2
        for index,(step,raw)in enumerate(zip(steps,stream)):
            before,after=step['before'],step['after'];count=after['step'];prefix=f'step-{index}:'
            check(prefix+'exact_contiguous_upstream_clock_and_public_boundary',before==previous and count-before['step']==8
                and raw['step']==count and raw['step_before']==before['step']and raw['compute_count_delta']==1
                and raw['integrity_errors']==[]and raw['active_before']==before['active'])
            check(prefix+'actual_sdk_termination_and_active_epoch_schedule',after['active']==expected_active[index]
                and [s['epoch']for s in after['states']]==expected_epochs[index]
                and step['truncated']==[False,False]
                and step['terminated']==[index in(1,5),index in(3,7)]
                and after['completed_episode_count']==sum(i<=index for i in (1,3,5,7)))
            check(prefix+'two_actual_sdk_rewards_and_world_rows',len(raw['rows'])==len(raw['actual_rewards'])==len(step['returned_rewards'])==2
                and [r['world']for r in raw['rows']]==[0,1])
            for world,row in enumerate(raw['rows']):
                epoch=before['states'][world]['epoch'];episode=catalog[(world,epoch)]
                stopped=episode['completed_step']<count
                assessment=dict(reward_class='unresolved'if stopped else None,measurement_valid=None,archive_custody_qualified=None)
                cost=-.0001*(8/240)if before['active'][world]else 0.
                components=dict(total=cost,terminal=0.,assay_cost=0.,time_cost=cost,duplicate=False)
                check(prefix+f'world-{world}:independent_unresolved_oracle_and_time_units',row['epoch']==epoch and row['step']==count
                    and row['dt_s']==8/240 and row['components']==components
                    and all(row['terminal_assessment'].get(k)==v for k,v in assessment.items())
                    and close(row['expected_reward'],cost)and close(row['actual_returned_reward'],cost)
                    and row['actual_returned_reward']==raw['actual_rewards'][world]==step['returned_rewards'][world])
                totals[world]+=row['actual_returned_reward']
                ledger=after['reward_ledger'][str(world)]
                check(prefix+f'world-{world}:actual_online_ledger_preserves_receipt',ledger['epoch']==epoch and ledger['step']==count
                    and ledger['assay_attempts']==0 and ledger['terminal']==assessment['reward_class']and ledger['components']==components)
            reset=[0]if index==1 else[1]if index==3 else[]
            check(prefix+'only_expected_selected_reset_and_pending_reward_epoch',after['reset_env_ids']==reset and after['reward_pending_reset']==reset)
            check(prefix+'finite_actual_rigid_body_properties_and_poses',len(after['root_view_mass_kg'])==2
                and all(close(m,.008)for m in after['root_view_mass_kg'])
                and len(after['root_view_inertia_kg_m2'])==2
                and all(len(m)==9 and all(type(v)in(int,float)and math.isfinite(v)for v in m)and all(m[j]>0 for j in(0,4,8))for m in after['root_view_inertia_kg_m2'])
                and all(len(pose)==7 and all(type(v)in(int,float)and math.isfinite(v)for v in pose)and .12<pose[2]<.25 for pose in after['physical']['robot'])
                and all(all(type(v)in(int,float)and math.isfinite(v)for v in joints)for joints in after['joints']))
            previous=after
        resets=record['resets'];science=record['reset_scientific_lineage'];public=record['reset_public_control_lineage']
        check('initial_and_two_selected_native_reset_proofs_retained',len(resets)==len(science)==len(public)==3
            and [r['worlds']for r in resets]==[[0,1],[0],[1]])
        for index,(reset,s,p)in enumerate(zip(resets,science,public)):
            ids=reset['worlds'];others=[w for w in range(2)if w not in ids]
            check(f'reset-{index}:no_neighbor_physical_or_scientific_mutation_no_hidden_step',reset['neighbor_state_and_jobs_unchanged']is True
                and s['worlds']==p['worlds']==ids and s['other_worlds']==p['other_worlds']==others
                and s['physics_step_before']==s['physics_step_after']
                and all(reset['before'][k][w]==reset['after'][k][w]for k in reset['before']for w in others)
                and all(s['before'][w]==s['after'][w]and p['before'][w]==p['after'][w]for w in others)
                and all(all(p['after'][w][key]is None for key in p['after'][w])for w in ids))
        sdk=record['training_reward_sdk_audit']
        check('no_sparse_rewards_or_assay_costs_and_exact_actual_totals',sdk['steps']==record['training_reward_compute_count']==9
            and sdk['all_actual_returns_match']is True and sdk['event_returns']==record.get('training_reward_events',[])==[]
            and len(sdk['world_totals'])==2 and all(close(a,b)for a,b in zip(sdk['world_totals'],totals))
            and record['training_reward_weights']==dict(valid=1.,invalid=-1.,unresolved=0.,assay_attempt_cost=.01,physical_second_cost=.0001))
        check('final_inactive_step_earns_zero_and_no_clock_cost',stream[-1]['active_before']==[False,False]
            and stream[-1]['actual_rewards']==[0.,0.]and previous['completed_episode_count']==4)
    except (KeyError,TypeError,ValueError,IndexError,OverflowError)as exc:
        check('well_formed_complete_raw_lifecycle:'+type(exc).__name__,False)
    return checks


def audit(folder,root):
    folder,root=Path(folder).resolve(),Path(root).resolve();checks=[];inputs={};error=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def read(path,raw=False):
        path=Path(path).resolve();path.relative_to(folder);data=path.read_bytes();inputs[str(path.relative_to(folder))]=hashlib.sha256(data).hexdigest()
        return data if raw else json.loads(data)
    try:
        admission=read(folder/'admission.json');record=read(folder/'execution.json');worker=read(folder/'worker/owner.json')
        check('predeclared_engineering_scope_and_completed_worker',admission['schema_version']=='native-boundary-lifecycle-1'
            and admission['num_envs']==2 and admission['epochs_per_world']==2 and admission['schedule']==[list(v)for v in SCHEDULE]
            and admission['scientific_assay_enabled']is False and record['status']=='completed'
            and worker['status']=='exited'and worker['returncode']==0 and worker['stopped']is True
            and not worker.get('termination_signal')and not worker.get('interruption_signal')
            and type(worker['owned_pid'])is int and worker['owned_pid']>0 and type(worker['owned_start_ticks'])is int and worker['owned_start_ticks']>0
            and worker['command']==[str(root/'vendor/IsaacLab-Arena/.venv/bin/python'),'-X','faulthandler','-u',
                str(root/'integrations/arena/qualify_native_boundary_lifecycle_v1.py'),'--worker','--output',str(folder)])
        check('actual_native_environment_action_reward_and_clock_interfaces',record['schema_version']=='native-boundary-lifecycle-execution-1'
            and record['environment_class']=='IsaacLabArenaManagerBasedRLEnv'and record['action_terms']==['laboratory']
            and record['reward_terms']==['experiment_utility']and record['physics_stepper']=='upstream_ManagerBasedRLEnv.step_only'
            and record['cached_result_replay_used']is False and record['scientific_assay_enabled']is False
            and admission['configuration_entrypoint']=='integrations/arena/furnished_interactive_workflow_v3.py'
            and set(admission['frozen_input_sha256'])=={'manager-room.usdc','network.json','backend.json','plan.json'})
        required={'labenv/__init__.py',
            'integrations/arena/qualify_native_boundary_lifecycle_v1.py','labenv/native_boundary_lifecycle_v1.py',
            'labenv/native_boundary_lifecycle_audit_v1.py','integrations/arena/furnished_interactive_workflow_v3.py',
            'integrations/arena/furnished_workflow_core_v2.py','integrations/arena/furnished_workflow_scene_v4.py',
            'integrations/arena/native_reward_terms_v1.py','labenv/native_reward_contract_v1.py'}
        check('owned_application_and_actual_sdk_inventory_are_explicit',required<=set(admission['source_sha256'])
            and set(admission['sdk_sha256'])==set(SDK.values())and set(record['actual_sdk_sources'])==set(SDK))
        for kind,copies in [('source_sha256','sources'),('sdk_sha256','sdk')]:
            for name,sha in admission[kind].items():
                if Path(name).is_absolute()or '..'in Path(name).parts:raise ValueError('Noncanonical source name')
                current=(root/name).resolve();current.relative_to(root)
                copied=(folder/copies/name).resolve();copied.relative_to(folder/copies)
                raw=read(copied,raw=True)
                check(kind+':'+name,hashlib.sha256(current.read_bytes()).hexdigest()==hashlib.sha256(raw).hexdigest()==sha)
        check('actual_four_imported_sdk_paths_match_before_construction',all(record['actual_sdk_sources'][module]==dict(path=name,sha256=admission['sdk_sha256'][name])for module,name in SDK.items()))
        for name,sha in admission['frozen_input_sha256'].items():check('frozen_input:'+name,hashlib.sha256(read(folder/name,raw=True)).hexdigest()==sha)
        check('actual_gpu_worker_owns_standard_lease',record['gpu_lease']['path']==str(root/'reports/.lab-gpu-owner.lock')
            and record['gpu_lease']['holder_pid']==worker['owned_pid'])
        raw=read(folder/'training-rewards.jsonl',raw=True);artifact=record['training_reward_sdk_audit']['step_returns_artifact']
        stream=[json.loads(line)for line in raw.splitlines()]
        check('all_actual_reward_stream_bytes_and_rows_bound',artifact==dict(path='training-rewards.jsonl',sha256=hashlib.sha256(raw).hexdigest(),rows=len(stream)))
        checks.extend(lifecycle_checks(record,stream))
    except (OSError,KeyError,TypeError,ValueError,IndexError,OverflowError)as exc:error=repr(exc)
    passed=error is None and bool(checks)and all(row['passed']for row in checks)
    return dict(schema_version='native-boundary-lifecycle-assessment-1',status='passed'if passed else'failed',
        native_boundary_reward_lifecycle_qualified=passed,actual_sdk_reward_returns_qualified=passed,
        selected_reset_isolation_qualified=passed,native_complete_bounded_workflow_qualified=False,
        scientific_assay_qualified=False,actual_model_policy_qualified=False,rl_training_qualified=False,
        empirical_fidelity_qualified=False,terminal_supervisor_qualified=False,checks=checks,error=error,input_sha256=inputs,
        scope=__doc__)
