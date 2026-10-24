"""Versioned boundary-only assessment with a complete UNUSED constructor plan.

Reuses the independently checked nine-step lifecycle oracle unchanged. No new
scientific, model, deformable-provider or RL-training capability is inferred.
"""
import hashlib
import json
from pathlib import Path
from .native_boundary_lifecycle_audit_v1 import SDK,SCHEDULE,lifecycle_checks
from .native_boundary_lifecycle_v3 import PLAN


def audit(folder,root):
    folder,root=Path(folder).resolve(),Path(root).resolve();checks=[];inputs={};error=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def read(path,raw=False):
        path=Path(path).resolve();path.relative_to(folder);data=path.read_bytes();inputs[str(path.relative_to(folder))]=hashlib.sha256(data).hexdigest()
        return data if raw else json.loads(data)
    try:
        admission=read(folder/'admission.json');record=read(folder/'execution.json');worker=read(folder/'worker/owner.json')
        check('predeclared_engineering_scope_and_completed_worker',admission['schema_version']=='native-boundary-lifecycle-3'
            and admission['num_envs']==2 and admission['epochs_per_world']==2 and admission['schedule']==[list(v)for v in SCHEDULE]
            and admission['scientific_assay_enabled']is False and record['status']=='completed'
            and worker['status']=='exited'and worker['returncode']==0 and worker['stopped']is True
            and not worker.get('termination_signal')and not worker.get('interruption_signal')
            and type(worker['owned_pid'])is int and worker['owned_pid']>0 and type(worker['owned_start_ticks'])is int and worker['owned_start_ticks']>0
            and worker['command']==[str(root/'vendor/IsaacLab-Arena/.venv/bin/python'),'-X','faulthandler','-u',
                str(root/'integrations/arena/qualify_native_boundary_lifecycle_v3.py'),'--worker','--output',str(folder)])
        check('syntactically_complete_plan_was_declared_unused',admission.get('unused_constructor_plan')is True and read(folder/'plan.json')==PLAN)
        check('actual_native_environment_action_reward_and_clock_interfaces',record['schema_version']=='native-boundary-lifecycle-execution-3'
            and record['environment_class']=='IsaacLabArenaManagerBasedRLEnv'and record['action_terms']==['laboratory']
            and record['reward_terms']==['experiment_utility']and record['physics_stepper']=='upstream_ManagerBasedRLEnv.step_only'
            and record['cached_result_replay_used']is False and record['scientific_assay_enabled']is False
            and admission['configuration_entrypoint']=='integrations/arena/furnished_interactive_workflow_v3.py'
            and set(admission['frozen_input_sha256'])=={'manager-room.usdc','network.json','backend.json','plan.json'})
        required={'labenv/__init__.py','labenv/native_boundary_lifecycle_v1.py','labenv/native_boundary_lifecycle_audit_v1.py',
            'integrations/arena/qualify_native_boundary_lifecycle_v3.py','labenv/native_boundary_lifecycle_v3.py',
            'labenv/native_boundary_lifecycle_audit_v3.py','integrations/arena/furnished_interactive_workflow_v3.py',
            'integrations/arena/furnished_workflow_core_v2.py','integrations/arena/furnished_workflow_scene_v4.py',
            'integrations/arena/native_reward_terms_v2.py','labenv/native_reward_contract_v1.py',
            'labenv/native_array_readback_v1.py'}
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
        snapshots=[record['initial_boundary']]+[point for row in record['boundary_steps']for point in (row['before'],row['after'])]
        check('genuine_Warp_root_view_arrays_and_Torch_native_masks_observed',len(snapshots)==19
            and all(point.get('actual_root_view_readback_types')==dict(masses='warp._src.types.array',
                inertias='warp._src.types.array',active_episode_mask='torch.Tensor',reset_env_ids='torch.Tensor',
                adapter='labenv.native_array_readback_v1.tensor')for point in snapshots))
    except (OSError,KeyError,TypeError,ValueError,IndexError,OverflowError)as exc:error=repr(exc)
    passed=error is None and bool(checks)and all(row['passed']for row in checks)
    return dict(schema_version='native-boundary-lifecycle-assessment-3',status='passed'if passed else'failed',
        native_boundary_reward_lifecycle_qualified=passed,actual_sdk_reward_returns_qualified=passed,
        actual_warp_root_view_readback_qualified=passed,
        selected_reset_isolation_qualified=passed,native_complete_bounded_workflow_qualified=False,
        scientific_assay_qualified=False,actual_model_policy_qualified=False,rl_training_qualified=False,
        empirical_fidelity_qualified=False,terminal_supervisor_qualified=False,checks=checks,error=error,input_sha256=inputs,
        scope=__doc__)
