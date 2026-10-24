"""Validate a real local model in one native furnished laboratory episode.

This is decision-stepped simulation, not realtime autonomy. Existing native
motion/provider implementations remain frozen. Only exact model choices can
request science; budget/model failure ends unresolved without an inserted action.
Physical, scientific, source/wire and numerical evidence are scored separately.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from labenv.owned_command import run_owned,watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.gpu_lease import GpuLease
from labenv.adaptive_source_closure_v3 import application_dependencies, native_registry
from labenv.native_scientist_actor_v1 import TASK, rollout_failure_status
from labenv.native_spatial_profile_v1 import load_qualified_profile, QualifiedInstrumentFactory
from labenv.native_prerequisite_contract_v1 import freeze_prerequisites


# Constructor compatibility only: the explicit-action controller overrides its
# queue and never executes this compiled plan. No reference recovery is supplied
# to the model or controller's runtime scientific queue.
PLAN=dict(schema_version='native-scientific-plan-1',commands=[dict(action='accept_result')])


def main():
    watch_parent();parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--after-owner-record',type=Path)
    parser.add_argument('--required-qualification',type=Path,action='append',default=[])
    parser.add_argument('--model-service',type=Path,default=ROOT/'reports/local-cpu-quant-agent-002')
    parser.add_argument('--profile-probe',type=Path,required=True)
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS);args=parser.parse_args();out=args.output.resolve()
    if not args.worker:
        profile=load_qualified_profile(ROOT,args.profile_probe)
        out.mkdir(parents=True,exist_ok=False)
        names=['integrations/arena/qualify_native_scientist_v2.py','integrations/arena/furnished_workflow_v1.py',
               'integrations/arena/furnished_workflow_scene_v3.py','integrations/arena/furnished_workflow_audit_v1.py','integrations/arena/furnished_workflow_audit_v2.py',
               'labenv/balance_acquisition.py','labenv/native_jobs.py','labenv/native_navigation.py','labenv/native_support.py',
               'labenv/native_support_audit.py','labenv/room_instrument_runtime.py','labenv/room_scientific.py',
               'labenv/native_scientific_plan.py','labenv/physical_facility.py','labenv/spatial_process.py',
               'labenv/spatial_process_kernels.py','labenv/spatial_fem.py','labenv/native_instrument_detail.py',
               'labenv/architected_geometry.py','labenv/owned_command.py','labenv/owned_job_dependency.py','labenv/gpu_lease.py']
        names+=['integrations/arena/native_scientist_policy_v2.py','integrations/arena/native_scientist_audit_v2.py','labenv/native_scientist_actor_v1.py','integrations/arena/furnished_interactive_workflow_v3.py','integrations/arena/furnished_interactive_audit_v2.py','labenv/native_skill_protocol.py']
        names+=['integrations/arena/furnished_workflow_core_v2.py','integrations/arena/furnished_workflow_scene_v4.py',
                'labenv/native_spatial_profile_v1.py','labenv/spatial_process_refined_v1.py',
                'integrations/arena/native_reward_terms_v1.py','labenv/native_reward_contract_v1.py','labenv/native_stop_contract_v1.py']
        names=[str(path.relative_to(ROOT))for path in application_dependencies(ROOT,names)]
        hashes={}
        for name in names:
            raw=(ROOT/name).read_bytes();target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);hashes[name]=hashlib.sha256(raw).hexdigest()
        for name in ('vendor/llama.cpp-cpu/tools/server/server-context.cpp','vendor/llama.cpp-cpu/tools/server/README.md'):
            raw=(ROOT/name).read_bytes();target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);hashes[name]=hashlib.sha256(raw).hexdigest()
        template=ROOT/'reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/world-0/native-room.usdc'
        (out/'source-room.usdc').write_bytes(template.read_bytes());network=json.loads(template.with_name('station-network.json').read_text())
        (out/'source-network.json').write_bytes(template.with_name('station-network.json').read_bytes())
        network.pop('spatial_architectures',None)
        network['room']['process_limits']='Bounded native-manager qualification uses a declared35x30x40mm8gsolid rigid handling proxy and fresh synthetic8%Neo-Hookean device jobs; no empirical fidelity or soft-body handling.'
        (out/'network.json').write_text(json.dumps(network,indent=2)+'\n')
        (out/'backend.json').write_bytes((ROOT/'configs/facilities/native-mobile-backend.json').read_bytes())
        (out/'plan.json').write_text(json.dumps(PLAN,indent=2)+'\n')
        (out/'numerical-profile.json').write_text(json.dumps(profile,indent=2)+'\n')
        sdk_names=['vendor/IsaacLab-Arena/isaaclab_arena/environments/isaaclab_arena_manager_based_env.py',
                   'vendor/IsaacLab-Arena/isaaclab_arena/environments/arena_env_builder.py',
                   'vendor/IsaacLab-Arena/isaaclab_arena/evaluation/policy_runner.py',
                   'vendor/IsaacLab-Arena/submodules/IsaacLab/source/isaaclab/isaaclab/envs/manager_based_rl_env.py']
        sdk={}
        for name in sdk_names:
            raw=(ROOT/name).read_bytes();path=out/'sdk'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);sdk[name]=hashlib.sha256(raw).hexdigest()
        service=args.model_service.resolve()
        if not service.is_relative_to(ROOT/'reports'):raise ValueError('Known owned local model service required')
        (out/'model-service').mkdir()
        for name in ('runtime.json','ready-proof.json','preparation.json'):(out/'model-service'/name).write_bytes((service/name).read_bytes())
        (out/'task.json').write_text(json.dumps(TASK,indent=2)+'\n')
        prerequisites=freeze_prerequisites(ROOT,out,args.required_qualification,
            flag='native_interactive_skills_qualified',
            configuration='integrations/arena/furnished_interactive_workflow_v3.py',profile=profile)
        admission=dict(schema_version='native-model-scientific-workflow-2',status='source_frozen_pending',scope=__doc__,num_envs=1,episodes_per_world=1,
                       source_sha256=hashes,sdk_sha256=sdk,
                       source_inventory_scope='Every existing owned application Python source at admission; SDK separately pinned',
                       native_source_registry=[str(path.relative_to(ROOT))for path in native_registry(ROOT)],
                       clock_policy='decision_boundary_hold',max_decisions=14,max_tokens_per_decision=64,
                       worker_entrypoint=str(Path(__file__).resolve().relative_to(ROOT)),
                       policy_entrypoint='integrations/arena/native_scientist_policy_v2.py',
                       configuration_entrypoint='integrations/arena/furnished_interactive_workflow_v3.py',
                       expected_decimation=8,expected_physics_dt_s=1/240,
                       numerical_profile=profile,training_reward_enabled=True,
                       prerequisites=prerequisites,
                       training_reward_scope='Private evaluator utility; absent from model observations and prompts; no learned policy',
                       model_actor=True,reference_scientific_sequence_used=False,
                       frozen_input_sha256={name:hashlib.sha256((out/name).read_bytes()).hexdigest()for name in('source-room.usdc','source-network.json','network.json','backend.json','plan.json','numerical-profile.json','task.json','model-service/runtime.json','model-service/ready-proof.json','model-service/preparation.json')},
                       complete_workflow_qualified=False,empirical_fidelity=False,learned_control=False)
        for prerequisite in prerequisites:
            admission['frozen_input_sha256'].update(prerequisite['frozen_copy_sha256'])
        admission['external_input_sha256']={name:sha for row in prerequisites for name,sha in row['external_input_sha256'].items()}
        (out/'admission.json').write_text(json.dumps(admission,indent=2)+'\n')
        if args.after_owner_record:
            wait_for_owner(args.after_owner_record,on_observation=lambda value:(out/'dependency.json').write_text(json.dumps(value,indent=2)+'\n'))
        for path in args.required_qualification:
            result=json.loads(path.read_text())
            if result.get('status')!='passed':
                (out/'dependency-refusal.json').write_text(json.dumps(dict(status='not_started',reason='required_native_controls_not_qualified',artifact=str(path),reported_status=result.get('status')),indent=2)+'\n')
                raise ValueError('A required bounded native control qualification did not pass')
        for name,sha in {**hashes,**sdk}.items():
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:raise ValueError('Native workflow source/SDK changed while queued')
        for name,sha in admission['external_input_sha256'].items():
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:raise ValueError('Qualified native prerequisite changed while queued')
        worker=run_owned([sys.executable,'-X','faulthandler','-u',str(Path(__file__).resolve()),'--worker','--output',str(out),'--model-service',str(service),'--profile-probe',str(args.profile_probe.resolve())],out/'worker',cwd=ROOT)
        result=dict(status='failed',native_complete_bounded_workflow_qualified=False)
        try:
            execution=json.loads((out/'execution.json').read_text())
            if execution.get('status')not in ('completed','unresolved_budget','unresolved_stale_reply','model_error'):
                raise RuntimeError('Native execution did not complete: '+str(execution.get('error','no worker error recorded')))
            if worker.get('returncode')!=0 or worker.get('termination_signal') or worker.get('interruption_signal'):
                raise RuntimeError('Native worker lifetime did not complete cleanly')
            token_command=[str(ROOT/'vendor/IsaacLab/.venv/bin/python'),'-u',str(ROOT/'scripts/qualify_native_token_integrity.py'),'--output',str(out/'token-review'),'--service',str(service),'--wire',str(out/'model-wire')]
            actual=json.loads((out/'actor.json').read_text())
            token_folder=None
            if actual.get('calls'):
                token_owner=run_owned(token_command,out/'token-command',cwd=ROOT)
                token_folder=out/'token-review'
            else:
                (out/'token-refusal.json').write_text(json.dumps(dict(status='not_started',reason='no_completed_actual_native_call_to_decode'),indent=2)+'\n')
            from integrations.arena.native_scientist_audit_v2 import audit
            result=audit(out,ROOT,token_folder=token_folder)
        except BaseException as exc:result.update(error=repr(exc));raise
        finally:(out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
        print(result['status'],len(result.get('checks',[])))
        return 0 if result.get('execution_integrity_passed')and worker['returncode']==0 else 1
    with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock'):
        admission=json.loads((out/'admission.json').read_text())
        for name,sha in {**admission['source_sha256'],**admission['sdk_sha256'],**admission['external_input_sha256']}.items():
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:raise ValueError('Native scientist captured source or SDK changed before physics admission')
        for name,sha in admission['frozen_input_sha256'].items():
            if hashlib.sha256((out/name).read_bytes()).hexdigest()!=sha:raise ValueError('Native scientist captured input changed before physics admission')
        from isaaclab.app import AppLauncher
        launcher=AppLauncher(headless=True);app=launcher.app;env=None
        execution=dict(status='failed',scope=__doc__,num_envs=1,clock_policy='decision_boundary_hold',body_readbacks={})
        policy=None
        try:
            from pxr import Usd,UsdGeom,UsdPhysics,PhysxSchema,Gf
            network=json.loads((out/'network.json').read_text());backend=json.loads((out/'backend.json').read_text());plan=json.loads((out/'plan.json').read_text())
            stage=Usd.Stage.Open(str(out/'source-room.usdc'))
            for name in('left','right'):UsdGeom.Cylinder(stage.GetPrimAtPath('/World/Mobile/'+name)).GetRadiusAttr().Set(backend['wheel_radius_m'])
            for name in('caster0','caster1'):UsdGeom.Sphere(stage.GetPrimAtPath('/World/Mobile/'+name)).GetRadiusAttr().Set(backend['caster_radius_m'])
            measurement=next(s for s in network['stations']if s['id']==network['transfer']['destination']);pos=measurement['sample_position_m']
            pan=stage.GetPrimAtPath('/World/TargetTray');pan.GetAttribute('xformOp:scale').Set(Gf.Vec3d(backend['balance_pan_width_m'],.12,.01))
            pan.GetAttribute('xformOp:translate').Set(Gf.Vec3d(pos[0]+backend['balance_pan_center_offset_x_m'],pos[1],pos[2]-.025))
            sample=stage.GetPrimAtPath('/World/PickSample');mass=UsdPhysics.MassAPI.Apply(sample);mass.CreateMassAttr(.008)
            mass.CreateDiagonalInertiaAttr(Gf.Vec3f(.008*(.03**2+.04**2)/12,.008*(.035**2+.04**2)/12,.008*(.035**2+.03**2)/12))
            PhysxSchema.PhysxRigidBodyAPI.Apply(sample).CreateSleepThresholdAttr(0.)
            for prim in stage.Traverse():
                if prim.HasAPI(UsdPhysics.RigidBodyAPI):PhysxSchema.PhysxContactReportAPI.Apply(prim).CreateThresholdAttr(0.)
            removed=[]
            for prim in list(stage.Traverse()):
                if not prim.IsA(UsdPhysics.Joint):continue
                joint=UsdPhysics.Joint(prim)
                targets=[str(target)for relationship in (joint.GetBody0Rel(),joint.GetBody1Rel())for target in relationship.GetTargets()]
                missing=[target for target in targets if not stage.GetPrimAtPath(target).IsValid()]
                if missing:
                    path=str(prim.GetPath())
                    if path not in ('/World/Bench3/Device/Joints/crosshead','/World/Bench3/Device/Joints/guard'):
                        raise RuntimeError('Unknown invalid physical joint target:'+path)
                    removed.append(dict(prim=path,targets=targets,missing_targets=missing,
                        reason='Obsolete decorative-device joint; operational actuator is the separate registered kinematic CompressionCrosshead/CompressionGuard'))
                    stage.RemovePrim(prim.GetPath())
            for name in ('CompressionCrosshead','CompressionGuard'):
                prim=stage.GetPrimAtPath('/World/'+name)
                if not prim.HasAPI(UsdPhysics.RigidBodyAPI)or UsdPhysics.RigidBodyAPI(prim).GetKinematicEnabledAttr().Get()is not True:
                    raise RuntimeError('Operational kinematic actuator is absent or invalid:'+name)
            adjustments=dict(removed_invalid_decorative_joints=removed,operational_actuators=['CompressionCrosshead','CompressionGuard'],all_remaining_joint_targets_valid=True)
            (out/'scene-adjustments.json').write_text(json.dumps(adjustments,indent=2)+'\n')
            template=out/'manager-room.usdc';stage.GetRootLayer().Export(str(template))
            from isaaclab_arena.scene.scene import Scene
            from isaaclab_arena.environments.isaaclab_arena_environment import IsaacLabArenaEnvironment
            from isaaclab_arena.environments.arena_env_builder import ArenaEnvBuilder
            from isaaclab_arena.environments.arena_env_builder_cfg import ArenaEnvBuilderCfg
            from isaaclab_arena.evaluation.policy_runner import rollout_policy
            from isaaclab_arena.metrics.metrics_logger import metrics_to_plain_python_types
            import importlib
            sdk_modules=('isaaclab_arena.environments.isaaclab_arena_manager_based_env',
                         'isaaclab_arena.environments.arena_env_builder',
                         'isaaclab_arena.evaluation.policy_runner','isaaclab.envs.manager_based_rl_env')
            pinned=json.loads((out/'admission.json').read_text())['sdk_sha256'];actual_sdk={}
            for name in sdk_modules:
                module=importlib.import_module(name);path=Path(module.__file__).resolve()
                if not path.is_relative_to(ROOT):raise RuntimeError('Imported native SDK entrypoint escaped the pinned repository')
                relative=str(path.relative_to(ROOT));sha=hashlib.sha256(path.read_bytes()).hexdigest()
                if pinned.get(relative)!=sha:raise RuntimeError('Imported native SDK differs from the frozen entrypoint:'+name)
                actual_sdk[name]=dict(path=relative,sha256=sha)
            if {row['path']for row in actual_sdk.values()}!=set(pinned):raise RuntimeError('Frozen native SDK entrypoint inventory differs from actual imports')
            execution['actual_sdk_sources']=actual_sdk
            from integrations.arena.native_scientist_policy_v2 import configuration,NativeScientistPolicy
            from integrations.arena.native_reward_terms_v1 import configure_rewards,RewardReturnAudit
            from integrations.arena.furnished_workflow_v1 import tensor
            profile=json.loads((out/'numerical-profile.json').read_text())
            factory=QualifiedInstrumentFactory(str(ROOT),str(ROOT/profile['probe']),profile['qualification_sha256'])
            task,callback=configuration(template,network,out,plan,instrument_factory=factory,reward_configure=configure_rewards)
            definition=IsaacLabArenaEnvironment(name='autolab_native_model_scientific_workflow_v2',scene=Scene(assets=[]),task=task,env_cfg_callback=callback)
            env=ArenaEnvBuilder(definition,ArenaEnvBuilderCfg(num_envs=1,env_spacing=16.,solve_relations=False)).make_registered()
            env=RewardReturnAudit(env)
            base=env.unwrapped;base.render_enabled=False
            admission=json.loads((out/'admission.json').read_text())
            def guard():
                for name,sha in {**admission['source_sha256'],**admission['sdk_sha256'],**admission['external_input_sha256']}.items():
                    if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:raise ValueError('Native scientist captured source or SDK changed')
                for name,sha in admission['frozen_input_sha256'].items():
                    if hashlib.sha256((out/name).read_bytes()).hexdigest()!=sha:raise ValueError('Native scientist captured input changed')
            def body_readback(label):
                view=base.furnished_workflow.sample.root_view
                execution['body_readbacks'][label]=dict(step=int(base._sim_step_counter),
                    mass_kg=tensor(view.get_masses()).cpu().reshape(-1).tolist(),inertia_kg_m2=tensor(view.get_inertias()).cpu().reshape(-1,9).tolist(),
                    source='Actual PhysX root_view.get_masses/get_inertias')
            body_readback('before')
            policy=NativeScientistPolicy(ROOT,out,args.model_service.resolve(),guard)
            metrics={};actor_status='completed'
            try:metrics=metrics_to_plain_python_types(rollout_policy(env,policy,num_steps=None,num_episodes=1))
            except Exception as exc:
                classified=rollout_failure_status(exc,policy.actor.record['status'])
                if classified is None:raise
                actor_status=classified
            policy.finish(base,actor_status);body_readback('after')
            base.furnished_workflow.monitor();base.furnished_workflow.capture_material_readbacks()
            execution.update(base.furnished_workflow.report)
            execution.update(status=actor_status,num_envs=1,metrics=metrics,environment_class=type(base).__name__,action_terms=base.action_manager.active_terms,
                             actual_decimation=int(base.cfg.decimation),physics_dt_s=float(base.cfg.sim.dt),environment_dt_s=float(base.step_dt),
                             scene_adjustments=adjustments,manager_room_sha256=hashlib.sha256(template.read_bytes()).hexdigest(),
                             policy_starts=policy.starts,policy_resets=policy.resets,physics_stepper='upstream_ManagerBasedRLEnv.step_only',cached_result_replay_used=False,
                             empirical_fidelity=False,learned_policy=False)
        except BaseException as exc:
            if env is not None and hasattr(env.unwrapped,'furnished_workflow'):execution.update(env.unwrapped.furnished_workflow.report)
            execution.update(status='failed',error=repr(exc));raise
        finally:
            if env is not None and hasattr(env.unwrapped,'furnished_workflow'):
                (out/'trajectories.json').write_text(json.dumps(env.unwrapped.furnished_workflow.frames,separators=(',',':'))+'\n')
            (out/'execution.json').write_text(json.dumps(execution,indent=2)+'\n')
            if env is not None:env.close()
            app.close()
    return 0


if __name__=='__main__':raise SystemExit(main())
