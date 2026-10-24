"""Actual native ready-abstention, reward return and selected-reset fixture.

Two real furnished worlds execute an explicit short engineering schedule. The
scientific assay is unavailable. No model, successful experiment, deformable
provider, general manipulation or RL training is qualified by this run.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from labenv.adaptive_source_closure_v3 import application_dependencies,native_registry
from labenv.gpu_lease import GpuLease
from labenv.owned_command import run_owned,watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.native_boundary_lifecycle_v3 import PLAN,SCHEDULE,SDK_MODULES,SDK_PATHS,validate_unused_plan,close_application


def save(path,value):
    path=Path(path);temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n');temporary.replace(path)


def verify(out):
    admission=json.loads((out/'admission.json').read_bytes())
    for group,copies in [('source_sha256','sources'),('sdk_sha256','sdk')]:
        for name,sha in admission[group].items():
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha or hashlib.sha256((out/copies/name).read_bytes()).hexdigest()!=sha:
                raise ValueError('Native boundary source or SDK bytes changed:'+name)
    for name,sha in admission['frozen_input_sha256'].items():
        if hashlib.sha256((out/name).read_bytes()).hexdigest()!=sha:raise ValueError('Native boundary input changed:'+name)
    return admission


def main():
    watch_parent();parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--after-owner-record',type=Path)
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args();out=args.output.resolve()
    if not out.is_relative_to(ROOT/'reports'):raise ValueError('Owned report output required')
    validate_unused_plan()
    if not args.worker:
        out.mkdir(parents=True,exist_ok=False)
        hashes={}
        for path in application_dependencies(ROOT,['integrations/arena/qualify_native_boundary_lifecycle_v3.py',
                'labenv/native_boundary_lifecycle_v3.py','labenv/native_boundary_lifecycle_audit_v3.py','labenv/native_array_readback_v1.py']):
            name=str(path.relative_to(ROOT));raw=path.read_bytes();target=out/'sources'/name
            target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);hashes[name]=hashlib.sha256(raw).hexdigest()
        sdk={}
        for name in SDK_PATHS:
            raw=(ROOT/name).read_bytes();target=out/'sdk'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);sdk[name]=hashlib.sha256(raw).hexdigest()
        originals={}
        source=ROOT/'reports/native-furnished-workflow-004'
        for name,original in {'manager-room.usdc':source/'manager-room.usdc','network.json':source/'network.json',
                'backend.json':source/'backend.json'}.items():
            (out/name).write_bytes(original.read_bytes());originals[name]=str(original.relative_to(ROOT))
        save(out/'plan.json',PLAN)
        admission=dict(schema_version='native-boundary-lifecycle-3',status='source_frozen_pending',scope=__doc__,
            num_envs=2,epochs_per_world=2,schedule=[list(row)for row in SCHEDULE],source_sha256=hashes,sdk_sha256=sdk,
            native_source_registry=[str(path.relative_to(ROOT))for path in native_registry(ROOT)],
            source_inventory_scope='Every owned application Python source existing at admission; imported SDK separately pinned',
            input_original_paths=originals,
            frozen_input_sha256={name:hashlib.sha256((out/name).read_bytes()).hexdigest()for name in ('manager-room.usdc','network.json','backend.json','plan.json')},
            configuration_entrypoint='integrations/arena/furnished_interactive_workflow_v3.py',
            unused_constructor_plan=True,scientific_assay_enabled=False,declared_provider='DisabledUnusedAssay',training_reward_enabled=True,
            native_complete_bounded_workflow_qualified=False,actual_model_policy_qualified=False,rl_training_qualified=False)
        save(out/'admission.json',admission)
        if args.after_owner_record:wait_for_owner(args.after_owner_record,on_observation=lambda value:save(out/'dependency.json',value))
        verify(out)
        worker=run_owned([sys.executable,'-X','faulthandler','-u',str(Path(__file__).resolve()),'--worker','--output',str(out)],out/'worker',cwd=ROOT)
        from labenv.native_boundary_lifecycle_audit_v3 import audit
        result=audit(out,ROOT);save(out/'qualification.json',result)
        print(json.dumps(dict(status=result['status'],checks=len(result['checks']),scope='Native boundary lifecycle only; no scientific experiment')))
        return 0 if result['native_boundary_reward_lifecycle_qualified']and worker.get('returncode')==0 else 1
    with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock')as lease:
        admission=verify(out)
        from isaaclab.app import AppLauncher
        app=AppLauncher(headless=True).app;env=None
        execution=dict(schema_version='native-boundary-lifecycle-execution-3',status='failed',scope=__doc__,num_envs=2,
            gpu_lease=lease.metadata(),scientific_assay_enabled=False,actual_model_policy=False,learned_policy=False)
        try:
            import importlib
            import torch
            from copy import deepcopy
            from isaaclab_arena.scene.scene import Scene
            from isaaclab_arena.environments.isaaclab_arena_environment import IsaacLabArenaEnvironment
            from isaaclab_arena.environments.arena_env_builder import ArenaEnvBuilder
            from isaaclab_arena.environments.arena_env_builder_cfg import ArenaEnvBuilderCfg
            actual={}
            for module_name in SDK_MODULES:
                module=importlib.import_module(module_name);path=Path(module.__file__).resolve();relative=str(path.relative_to(ROOT))
                sha=hashlib.sha256(path.read_bytes()).hexdigest()
                if admission['sdk_sha256'].get(relative)!=sha:raise ValueError('Actual imported SDK differs:'+module_name)
                actual[module_name]=dict(path=relative,sha256=sha)
            if {v['path']for v in actual.values()}!=set(admission['sdk_sha256']):raise ValueError('Actual SDK inventory changed')
            execution['actual_sdk_sources']=actual
            from integrations.arena.furnished_interactive_workflow_v3 import configuration
            from integrations.arena.native_reward_terms_v2 import configure_rewards,RewardReturnAudit
            from labenv.native_boundary_lifecycle_v3 import DisabledUnusedAssay,snapshot
            task,callback=configuration(out/'manager-room.usdc',json.loads((out/'network.json').read_bytes()),out,
                json.loads((out/'plan.json').read_bytes()),instrument_factory=DisabledUnusedAssay,reward_configure=configure_rewards)
            definition=IsaacLabArenaEnvironment(name='autolab_native_boundary_lifecycle_v3',scene=Scene(assets=[]),task=task,env_cfg_callback=callback)
            env=ArenaEnvBuilder(definition,ArenaEnvBuilderCfg(num_envs=2,env_spacing=16.,solve_relations=False)).make_registered()
            env=RewardReturnAudit(env);base=env.unwrapped;base.render_enabled=False;base.configure_episode_limit(4)
            observation,_=env.reset()
            base.furnished_workflow.report['process_scope']='Scientific provider explicitly disabled; no measurement or material response'
            execution.update(actual_decimation=int(base.cfg.decimation),physics_dt_s=float(base.cfg.sim.dt),environment_dt_s=float(base.step_dt),
                environment_class=type(base).__name__,action_terms=list(base.action_manager.active_terms),reward_terms=list(base.reward_manager.active_terms),
                physics_stepper='upstream_ManagerBasedRLEnv.step_only',cached_result_replay_used=False)
            execution['boundary_steps']=[]
            execution['initial_boundary']=snapshot(base)
            for index,values in enumerate(SCHEDULE):
                verify(out);before=snapshot(base)
                action=torch.tensor(values,device=base.device,dtype=torch.float32).reshape(2,1)
                with torch.inference_mode():observation,rewards,terminated,truncated,_=env.step(action)
                execution['boundary_steps'].append(dict(index=index,action=list(values),before=before,after=snapshot(base),
                    returned_rewards=rewards.detach().cpu().reshape(-1).tolist(),terminated=terminated.cpu().tolist(),truncated=truncated.cpu().tolist()))
            base.furnished_workflow.monitor()
            execution.update(deepcopy(base.furnished_workflow.report))
            execution.update(schema_version='native-boundary-lifecycle-execution-3',scope=__doc__,
                status='completed',num_envs=2,disabled_assay=base.furnished_workflow.spatial.report())
        except BaseException as exc:
            if env is not None and hasattr(env.unwrapped,'furnished_workflow'):
                execution.update(deepcopy(env.unwrapped.furnished_workflow.report));execution['disabled_assay']=env.unwrapped.furnished_workflow.spatial.report()
            execution.update(schema_version='native-boundary-lifecycle-execution-3',scope=__doc__,status='failed',error=repr(exc),traceback=traceback.format_exc());raise
        finally:
            save(out/'execution.json',execution)
            if env is not None:env.close()
            close_application(app,execution)
    return 0


if __name__=='__main__':raise SystemExit(main())
