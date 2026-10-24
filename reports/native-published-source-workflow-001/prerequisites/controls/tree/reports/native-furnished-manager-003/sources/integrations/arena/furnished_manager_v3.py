"""Native Arena managers for a furnished laboratory and mobile articulation.

Import after AppLauncher. This task exposes actual wheel/arm/gripper control and
contact-based scientific commands. It does not port the existing complete mobile
workflow state machine or qualify general manipulation/learned control.
"""
import torch
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import ArticulationCfg,AssetBaseCfg,RigidObjectCfg
from isaaclab.envs.mdp import JointPositionActionCfg,JointVelocityActionCfg
from isaaclab.managers import EventTermCfg,ObservationTermCfg
from isaaclab.sensors import ContactSensorCfg
from isaaclab.utils import configclass
import isaaclab.sim as sim
from isaaclab_arena.policy.policy_base import PolicyBase,PolicyCfg
from integrations.arena.balance_task import BalanceSupportTask
from integrations.arena.instrument_actions import ScientificInstrumentAction,ScientificInstrumentActionCfg,InstrumentActionsCfg,InstrumentObservationGroup,InstrumentObservationsCfg
from integrations.arena.scientific_interface import ScientificBalanceInterface
from integrations.arena.instrument_policy import ScientificInstrumentPolicy


class RoomBalanceInterface(ScientificBalanceInterface):
    def command(self,action,env_ids=None):
        if action!='withdraw_support':return super().command(action,env_ids)
        if env_ids is None:ids=torch.arange(self.env.num_envs,device=self.env.device)
        else:
            values=list(env_ids)
            if not values or any(type(i)is not int or i<0 or i>=self.env.num_envs for i in values)or len(values)!=len(set(values)):raise ValueError('Unique in-range world IDs required')
            ids=torch.tensor(values,dtype=torch.long,device=self.env.device)
        support=self.env.scene['support'];pose=support.data.root_pose_w.torch[ids].clone()
        target=support.data.default_root_state[ids,2]+self.env.scene.env_origins[ids,2]-.03
        moved=pose[:,2]>target+1e-5;pose[:,2]=torch.minimum(pose[:,2],target);support.write_root_pose_to_sim(pose,env_ids=ids)
        self.revision[ids]+=moved.long();self.accepted[ids[moved]]=False
        return dict(outcome='commanded',measurement_invalidated=moved.cpu().tolist(),requires_settling=True)


class RoomInstrumentAction(ScientificInstrumentAction):
    def __init__(self,cfg,env):
        super().__init__(cfg,env);env.scientific_interface=RoomBalanceInterface(env);env.furnished_reset_lineage=[]


@configclass
class RoomInstrumentActionCfg(ScientificInstrumentActionCfg):
    class_type:type=RoomInstrumentAction


@configclass
class RoomActionsCfg(InstrumentActionsCfg):
    instrument:RoomInstrumentActionCfg=RoomInstrumentActionCfg()
    wheels:JointVelocityActionCfg=JointVelocityActionCfg(asset_name='robot',joint_names=['leftJoint','rightJoint'],scale=2.)
    arm:JointPositionActionCfg=JointPositionActionCfg(asset_name='robot',joint_names=['panda_joint[1-7]'],scale=.02,use_default_offset=True)
    gripper:JointPositionActionCfg=JointPositionActionCfg(asset_name='robot',joint_names=['panda_finger_joint.*'],scale=.01,use_default_offset=True)


def actual_odometry(env):
    pose=env.scene['robot'].data.root_pose_w.torch.clone();pose[:,:3]-=env.scene.env_origins
    return pose


def actual_joints(env):return env.scene['robot'].data.joint_pos.torch


@configclass
class RoomObservationGroup(InstrumentObservationGroup):
    odometry:ObservationTermCfg=ObservationTermCfg(func=actual_odometry)
    joint_positions:ObservationTermCfg=ObservationTermCfg(func=actual_joints)


@configclass
class RoomObservationsCfg(InstrumentObservationsCfg):
    policy:RoomObservationGroup=RoomObservationGroup()


def room_task(template,network,backend,reset_log):
    measurement=next(s for s in network['stations']if s['id']=='measurement');position=measurement['sample_position_m'];support_position=[position[0]+backend['external_support_offset_x_m'],position[1],position[2]-.025+backend['external_support_height_offset_m']]
    joints={'leftJoint|rightJoint|stabilizerJoint.*':0.,'panda_joint1':0.,'panda_joint2':-.569,'panda_joint3':0.,'panda_joint4':-2.81,'panda_joint5':0.,'panda_joint6':3.037,'panda_joint7':.741,'panda_finger_joint.*':.04}
    @configclass
    class Room:
        ground=AssetBaseCfg(prim_path='/World/NativeManagerGround',spawn=sim.GroundPlaneCfg(color=(.20,.23,.26)))
        cell=AssetBaseCfg(prim_path='{ENV_REGEX_NS}/Cell',spawn=sim.UsdFileCfg(usd_path=str(template)))
        robot=ArticulationCfg(prim_path='{ENV_REGEX_NS}/Cell/Mobile/chassis',spawn=None,
            init_state=ArticulationCfg.InitialStateCfg(pos=(*measurement['dock_xy_m'],.18),joint_pos=joints),
            actuators=dict(wheels=ImplicitActuatorCfg(joint_names_expr=['leftJoint','rightJoint'],stiffness=0.,damping=200.,effort_limit_sim=40.),
                           feet=ImplicitActuatorCfg(joint_names_expr=['stabilizerJoint.*'],stiffness=100000.,damping=1000.,effort_limit_sim=500.),
                           arm=ImplicitActuatorCfg(joint_names_expr=['panda_joint[1-7]'],stiffness=4000.,damping=80.),
                           gripper=ImplicitActuatorCfg(joint_names_expr=['panda_finger_joint.*'],stiffness=None,damping=None)))
        sample=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Cell/PickSample',spawn=None,init_state=RigidObjectCfg.InitialStateCfg(pos=tuple(position)))
        support=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Cell/DiagnosticSupport',spawn=None,init_state=RigidObjectCfg.InitialStateCfg(pos=tuple(support_position)))
        sample_contact=ContactSensorCfg(prim_path='{ENV_REGEX_NS}/Cell/PickSample',update_period=0.,max_contact_data_count_per_prim=256,filter_prim_paths_expr=['{ENV_REGEX_NS}/Cell/TargetTray','{ENV_REGEX_NS}/Cell/DiagnosticSupport'])
    def reset(env,env_ids):
        if env_ids is None:env_ids=torch.arange(env.num_envs,device=env.device)
        def snapshot():
            def finite(value):
                if isinstance(value,list):return [finite(item)for item in value]
                if isinstance(value,float)and not __import__('math').isfinite(value):return None
                return value
            return {name:finite(getattr(env.scientific_interface,name).cpu().tolist())for name in ('revision','reading_revision','mass','accepted')}
        before=snapshot();physics_step=int(env._sim_step_counter)
        for name in ('robot','sample','support'):
            asset=env.scene[name];state=asset.data.default_root_state[env_ids].clone();state[:,:3]+=env.scene.env_origins[env_ids]
            if name=='support':state[env_ids%2==1,2]-=.03
            asset.write_root_pose_to_sim(state[:,:7],env_ids=env_ids);asset.write_root_velocity_to_sim(state[:,7:],env_ids=env_ids)
            if name=='robot':asset.write_joint_state_to_sim(asset.data.default_joint_pos[env_ids],asset.data.default_joint_vel[env_ids],env_ids=env_ids)
        # This must be a declared reset event, not an instance-only config field:
        # Arena combines dataclass fields and drops dynamically added attributes.
        env.scientific_interface.reset(env_ids)
        ids=env_ids.cpu().tolist();others=[i for i in range(env.num_envs)if i not in ids]
        env.furnished_reset_lineage.append(dict(worlds=ids,other_worlds=others,before=before,after=snapshot(),physics_step_before=physics_step,physics_step_after=int(env._sim_step_counter)))
        reset_log.append(ids)
    @configclass
    class Events:
        room_reset=EventTermCfg(func=reset,mode='reset')
    return BalanceSupportTask(Room(),Events(),sensor_name='sample_contact',mass_kg=.008,episode_length_s=20.,require_acceptance=True)


class FurnishedManagerPolicy(PolicyBase):
    def __init__(self):
        super().__init__(PolicyCfg());self.scientific=ScientificInstrumentPolicy();self.frames=[];self.age=None
    def reset(self,env_ids=None):
        self.scientific.reset(env_ids)
        if self.age is not None:
            if env_ids is None:self.age.zero_()
            else:self.age[env_ids]=0
    def get_action(self,env,observation):
        base=env.unwrapped
        if self.age is None:self.age=torch.zeros(base.num_envs,device=base.device,dtype=torch.long)
        instrument=self.scientific.get_action(env,observation);action=torch.zeros((base.num_envs,base.action_manager.total_action_dim),device=base.device);action[:,0]=instrument[:,0]
        # A minimum motor/settling interval prevents clear-support worlds from
        # repeatedly consuming a global episode budget before shared-support
        # worlds finish their first diagnostic cycle.
        action[self.age<120,0]=0
        active=self.age<60;action[active,1:3]=.25;action[active,3]=.2;action[active,-2:]=-.3
        self.frames.append(dict(step=len(self.frames),odometry=observation['policy']['odometry'].cpu().tolist(),joints=observation['policy']['joint_positions'].cpu().tolist(),instrument=observation['policy']['instrument'].cpu().tolist(),actions=action.cpu().tolist()))
        self.age+=1;return action
