"""Compose an actual native Arena scene/task for the full bounded workflow."""
import torch
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import ArticulationCfg, AssetBaseCfg, RigidObjectCfg
from isaaclab.managers import EventTermCfg, ObservationTermCfg, ObservationGroupCfg, TerminationTermCfg
from isaaclab.sensors import ContactSensorCfg
from isaaclab.utils import configclass
import isaaclab.sim as sim
from isaaclab_arena.metrics.success_rate import SuccessRateMetric
from isaaclab_arena.policy.policy_base import PolicyBase, PolicyCfg
from isaaclab_arena.progress_tracking.completion_criteria import CompletionCriteria
from isaaclab_arena.tasks.task_base import TaskBase
from isaaclab_arena.tasks.task_termination_cfg import TaskTerminationCfg

from integrations.arena.furnished_workflow_v1 import NativeWorkflowAction, NativeWorkflowActionCfg
from copy import deepcopy
import dataclasses


def complete_and_valid(env):
    return torch.tensor([s.get('done', False) and s.get('scientific_valid', False) for s in env.furnished_workflow.states], device=env.device, dtype=torch.bool)


def complete_but_invalid(env):
    return torch.tensor([s.get('done', False) and not s.get('scientific_valid', False) for s in env.furnished_workflow.states], device=env.device, dtype=torch.bool)


def public_workflow_state(env):
    return torch.tensor([[float(s['ready']), float(s['running']), float(s['done']),
                          float((s.get('mass') or {}).get('kg', 0.)),
                          float(s.get('mass') is not None and s['mass']['revision'] == s.get('support_revision')),
                          float((s.get('assay') or {}).get('elastic_strain_energy_J', 0.))]
                         for s in env.furnished_workflow.states], device=env.device)


def validate_native_scene(env, network):
    """Actual runtime registration, body targets and contact coverage, not furniture."""
    from pxr import UsdPhysics
    required={'compression_crosshead','compression_guard'}
    bodies=['Mobile/'+name for name in ('chassis','left','right','caster0','caster1')]
    bodies+=['Arm/panda_link'+str(i)for i in range(1,8)]+['Arm/panda_hand','Arm/panda_leftfinger','Arm/panda_rightfinger']
    bodies+=['Mobile/stabilizer'+str(i)for i in range(4)]
    sensors={f'obstacle_contact_{i}'for i in range(len(bodies))}
    observed={name for name in env.scene.sensors if name.startswith('obstacle_contact_')}
    if observed!=sensors:raise RuntimeError('Native workflow monitored-body sensors missing or duplicated')
    registrations=[]
    for name, key in [('compression_crosshead',network['spatial_instrument']['crosshead_prim']),('compression_guard',network['compression_guard']['prim'])]:
        asset=env.scene[name]
        if asset.num_instances!=env.num_envs:raise RuntimeError('Native actuator does not have one instance per world')
        for world in range(env.num_envs):
            path=f'/World/envs/env_{world}/Cell/'+key
            prim=env.sim.stage.GetPrimAtPath(path)
            if not prim.IsValid() or not prim.HasAPI(UsdPhysics.RigidBodyAPI) or UsdPhysics.RigidBodyAPI(prim).GetKinematicEnabledAttr().Get()is not True:
                raise RuntimeError('Native actuator is not a real kinematic rigid body:'+path)
            registrations.append(dict(world=world,entity=name,prim=path,kinematic_rigid_body=True))
    runtime_monitors=[]
    for i,body in enumerate(bodies):
        sensor=env.scene[f'obstacle_contact_{i}']
        expected_path=env.scene.env_regex_ns+'/Cell/'+body
        expected_filters=[env.scene.env_regex_ns+'/Cell/'+name for name in network['contact_partners']]
        if sensor.cfg.prim_path!=expected_path or sensor.cfg.filter_prim_paths_expr!=expected_filters:
            raise RuntimeError('Native contact monitor changed its expanded runtime coverage:'+str((sensor.cfg.prim_path,expected_path,sensor.cfg.filter_prim_paths_expr,expected_filters)))
        runtime_monitors.append(dict(sensor=f'obstacle_contact_{i}',prim_path=sensor.cfg.prim_path,filter_prim_paths_expr=list(sensor.cfg.filter_prim_paths_expr)))
        for world in range(env.num_envs):
            path=f'/World/envs/env_{world}/Cell/'+body
            if not env.sim.stage.GetPrimAtPath(path).HasAPI(UsdPhysics.RigidBodyAPI):
                raise RuntimeError('Native monitored robot body is not rigid:'+path)
    return dict(actuator_entities=sorted(required),actuator_bodies=registrations,
                monitored_body_sensor_names=sorted(sensors),monitored_robot_bodies=bodies,
                monitored_contact_partners=list(network['contact_partners']),runtime_monitor_configuration=runtime_monitors,env_regex_ns=env.scene.env_regex_ns,num_envs=env.num_envs)


class VerifiedNativeWorkflowAction(NativeWorkflowAction):
    def __init__(self,cfg,env):
        registration=validate_native_scene(env,cfg.network)
        super().__init__(cfg,env)
        env.furnished_workflow.report['native_scene_registration']=registration


@configclass
class VerifiedNativeWorkflowActionCfg(NativeWorkflowActionCfg):
    class_type:type=VerifiedNativeWorkflowAction


def reset_workflow(env, env_ids):
    workflow=env.furnished_workflow
    ids=list(range(env.num_envs))if env_ids is None else list(torch.as_tensor(env_ids).cpu().tolist())
    others=[world for world in range(env.num_envs)if world not in ids]
    fields=('mass','assay','support_revision','assay_job_id','accepted','scientific_valid','evaluation','loaded_station')
    snapshot=lambda:[{key:deepcopy(state.get(key))for key in fields}for state in workflow.states]
    before=snapshot();step=int(env._sim_step_counter)
    workflow.reset(env_ids)
    after=snapshot()
    if any(before[i]!=after[i]for i in others):raise RuntimeError('Native reset changed neighboring scientific lineage')
    workflow.report.setdefault('reset_scientific_lineage',[]).append(dict(worlds=ids,other_worlds=others,
        before=before,after=after,physics_step_before=step,physics_step_after=int(env._sim_step_counter)))
    workflow.report['native_scene_registration']=validate_native_scene(env,workflow.network)


@configclass
class NativeWorkflowEvents:
    laboratory=EventTermCfg(func=reset_workflow, mode='reset')


@configclass
class NativeWorkflowObservationGroup(ObservationGroupCfg):
    workflow=ObservationTermCfg(func=public_workflow_state)
    concatenate_terms: bool=False
    enable_corruption: bool=False


@configclass
class NativeWorkflowObservations:
    policy: NativeWorkflowObservationGroup=NativeWorkflowObservationGroup()


def configuration(template, network, output, plan):
    from pxr import Usd, UsdGeom
    source=network['transfer']['source']
    station=next(s for s in network['stations'] if s['id']==source)
    measurement=next(s for s in network['stations'] if s['id']==network['transfer']['destination'])
    support_position=(measurement['sample_position_m'][0]+.04,measurement['sample_position_m'][1],measurement['sample_position_m'][2]-.025+.0002)
    joints={'leftJoint|rightJoint|stabilizerJoint.*':0.,'panda_joint1':0.,'panda_joint2':-.569,'panda_joint3':0.,
            'panda_joint4':-2.81,'panda_joint5':0.,'panda_joint6':3.037,'panda_joint7':.741,'panda_finger_joint.*':.04}
    @configclass
    class Laboratory:
        ground=AssetBaseCfg(prim_path='/World/NativeWorkflowGround',spawn=sim.GroundPlaneCfg(color=(.20,.23,.26)))
        cell=AssetBaseCfg(prim_path='{ENV_REGEX_NS}/Cell',spawn=sim.UsdFileCfg(usd_path=str(template)))
        robot=ArticulationCfg(prim_path='{ENV_REGEX_NS}/Cell/Mobile/chassis',spawn=None,
            init_state=ArticulationCfg.InitialStateCfg(pos=(*station['dock_xy_m'],.18),joint_pos=joints),
            actuators=dict(wheels=ImplicitActuatorCfg(joint_names_expr=['leftJoint','rightJoint'],stiffness=0.,damping=200.,effort_limit_sim=40.),
                feet=ImplicitActuatorCfg(joint_names_expr=['stabilizerJoint.*'],stiffness=100000.,damping=1000.,effort_limit_sim=500.),
                arm=ImplicitActuatorCfg(joint_names_expr=['panda_joint[1-7]'],stiffness=4000.,damping=80.),
                gripper=ImplicitActuatorCfg(joint_names_expr=['panda_finger_joint.*'],stiffness=None,damping=None)))
        sample=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Cell/PickSample',spawn=None,init_state=RigidObjectCfg.InitialStateCfg(pos=tuple(station['sample_position_m'])))
        support=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Cell/DiagnosticSupport',spawn=None,init_state=RigidObjectCfg.InitialStateCfg(pos=support_position))
        sample_contacts=ContactSensorCfg(prim_path='{ENV_REGEX_NS}/Cell/PickSample',update_period=0.,max_contact_data_count_per_prim=256,
            filter_prim_paths_expr=['{ENV_REGEX_NS}/Cell/Arm/panda_leftfinger','{ENV_REGEX_NS}/Cell/Arm/panda_rightfinger',
                                   '{ENV_REGEX_NS}/Cell/TargetTray','{ENV_REGEX_NS}/Cell/TransferPad1',
                                   '{ENV_REGEX_NS}/Cell/DiagnosticSupport','{ENV_REGEX_NS}/Cell/'+network['spatial_instrument']['pad_prim']])
    extra_fields={}
    stage=Usd.Stage.Open(str(template))
    for name,key in [('compression_crosshead',network['spatial_instrument']['crosshead_prim']),('compression_guard',network['compression_guard']['prim'])]:
        matrix=UsdGeom.Xformable(stage.GetPrimAtPath('/World/'+key)).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
        pos=matrix.ExtractTranslation();quat=matrix.ExtractRotationQuat();xyz=quat.GetImaginary()
        extra_fields[name]=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Cell/'+key,spawn=None,
            init_state=RigidObjectCfg.InitialStateCfg(pos=tuple(pos),rot=(*xyz,quat.GetReal())))
    bodies=['Mobile/'+name for name in('chassis','left','right','caster0','caster1')]
    bodies+=['Arm/panda_link'+str(i) for i in range(1,8)]+['Arm/panda_hand','Arm/panda_leftfinger','Arm/panda_rightfinger']
    bodies+=['Mobile/stabilizer'+str(i) for i in range(4)]
    for i,body in enumerate(bodies):
        extra_fields['obstacle_contact_'+str(i)]=ContactSensorCfg(prim_path='{ENV_REGEX_NS}/Cell/'+body,
            update_period=0.,max_contact_data_count_per_prim=128,
            filter_prim_paths_expr=['{ENV_REGEX_NS}/Cell/'+name for name in network['contact_partners']])
    # Arena combines declared dataclass fields, not attributes added to an
    # already constructed instance. Declare every actuator/sensor before wrapping.
    scene=configclass(type('NativeWorkflowLaboratory',(Laboratory,),extra_fields))()
    if not set(extra_fields)<=set(field.name for field in dataclasses.fields(scene)):
        raise RuntimeError('Native workflow actuator or contact config was not declared')
    @configclass
    class Actions:
        laboratory=VerifiedNativeWorkflowActionCfg(network=network,output=str(output),plan=plan)
    class WorkflowTask(TaskBase):
        def __init__(self):
            super().__init__(episode_length_s=1200.,task_description='Physically prepare, weigh, diagnose support, test8%elastic compression and archive a specimen with current scientific lineage.')
        def get_scene_cfg(self):return scene
        def get_events_cfg(self):return NativeWorkflowEvents()
        def get_termination_cfg(self):
            return TaskTerminationCfg(timeout_s=1200.,success=[CompletionCriteria(name='archived_scientifically_valid',predicate_sequence=[complete_and_valid])],
                                      failures={'invalid_science':TerminationTermCfg(func=complete_but_invalid)})
        def get_metrics(self):return [SuccessRateMetric()]
        def get_mimic_env_cfg(self,arm_mode):return None
    def configure(cfg):
        cfg.actions=Actions();cfg.observations=NativeWorkflowObservations();cfg.sim.dt=1/240;cfg.decimation=8
        return cfg
    return WorkflowTask(),configure


class NativeWorkflowReferencePolicy(PolicyBase):
    def __init__(self):
        super().__init__(PolicyCfg());self.starts=[];self.resets=[]
    def reset(self,env_ids=None):
        self.resets.append(None if env_ids is None else env_ids.cpu().tolist())
    def get_action(self,env,observation):
        base=env.unwrapped
        ready=observation['policy']['workflow'][:,0]>.5
        active=base.active_episode_mask
        action=torch.zeros((base.num_envs,1),device=base.device)
        action[ready&active,0]=1
        worlds=torch.where(ready&active)[0].cpu().tolist()
        if worlds:self.starts.append(dict(step=int(base._sim_step_counter),worlds=worlds))
        return action
