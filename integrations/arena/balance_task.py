"""Arena task adapter for an externally assembled balance/support scene.

Targets upstream dc775643623c501a755fa372613051a06733ee0b. Import only after
SimulationApp in the supported Arena runtime. Basic build/reset/contact termination is qualified at 4/16/64 environments.
Full robot control and scientific-agent evaluator integration remain open.

The owner supplies scene/events, a sample contact sensor filtering pan then
external support, and a rigid sample asset. The predicate uses evaluator-only
physical truth; never include it in agent observations. This task qualifies
physical support restoration, not an agent's acceptance or stale-reading logic.
"""
from functools import partial
from copy import deepcopy
from isaaclab.managers import EventTermCfg
from isaaclab.utils import configclass
import torch
from isaaclab_arena.tasks.task_base import TaskBase
from isaaclab_arena.tasks.task_termination_cfg import TaskTerminationCfg
from isaaclab_arena.progress_tracking.completion_criteria import CompletionCriteria
from isaaclab_arena.metrics.success_rate import SuccessRateMetric


def support_restored(env, sensor_name, sample_name, mass_kg, require_acceptance=False):
    sensor=env.scene.sensors[sensor_name]
    raw=sensor.data.normal_force_matrix_w
    forces=raw.torch if raw is not None else None
    if forces is None or forces.shape[-2]!=2:
        raise RuntimeError('Expected two normal-contact filters [pan, external_support]')
    # One rigid sample body; aggregate contact force to each filter.
    forces=forces.sum(dim=1)
    pan=forces[:,0,2];external=torch.linalg.vector_norm(forces[:,1,:],dim=-1)
    speed=torch.linalg.vector_norm(env.scene[sample_name].data.root_lin_vel_w.torch,dim=-1)
    physical=(torch.abs(pan/(mass_kg*9.81)-1)<=.05)&(external<.001)&(speed<.001)
    if require_acceptance:
        interface=getattr(env,'scientific_interface',None)
        if interface is None:return torch.zeros_like(physical)
        fresh=interface.reading_revision==interface.revision
        accurate=torch.abs(interface.mass/mass_kg-1)<=.05
        return physical&interface.accepted&fresh&accurate
    return physical


def reset_scientific_interface(env,env_ids):
    interface=getattr(env,'scientific_interface',None)
    if interface is not None:interface.reset(env_ids)

@configclass
class ScientificResetEvents:
    scientific_lineage=EventTermCfg(func=reset_scientific_interface,mode='reset')

class BalanceSupportTask(TaskBase):
    """Compose upstream completion and success metrics around real contact sensors."""
    def __init__(self,scene_cfg,events_cfg,*,sensor_name='sample_contact',sample_name='sample',mass_kg=.008,episode_length_s=30.,require_acceptance=False):
        if mass_kg<=0:raise ValueError('Positive mass required')
        super().__init__(episode_length_s=episode_length_s,task_description='Restore settled specimen support on the balance without external load sharing.')
        self.scene_cfg=scene_cfg;self.events_cfg=deepcopy(events_cfg)
        if require_acceptance:
            if self.events_cfg is None:self.events_cfg=ScientificResetEvents()
            else:self.events_cfg.scientific_lineage=EventTermCfg(func=reset_scientific_interface,mode='reset')
        self.predicate=partial(support_restored,sensor_name=sensor_name,sample_name=sample_name,mass_kg=mass_kg,require_acceptance=require_acceptance)
    def get_scene_cfg(self):return self.scene_cfg
    def get_events_cfg(self):return self.events_cfg
    def get_termination_cfg(self):
        return TaskTerminationCfg(timeout_s=self.episode_length_s,success=[CompletionCriteria(name='support_restored',predicate_sequence=[self.predicate])])
    def get_metrics(self):return [SuccessRateMetric()]
    def get_mimic_env_cfg(self,arm_mode):
        return None
