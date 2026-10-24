"""Actual local source-domain choices at released native skill boundaries.

This imports the source workflow configuration, never an elastic configuration.
The caller must configure it with interactive=True and the source factory/domain.
No native or model deployment is launched by importing this module.
"""
from copy import deepcopy
from pathlib import Path
import torch
from isaaclab_arena.policy.policy_base import PolicyBase, PolicyCfg
from integrations.arena.furnished_source_workflow_v1 import configuration, InteractiveSourceWorkflow
from labenv.scientific_skill_actor_v2 import source_actor
from labenv.quantized_cpu_inference import NativeCPUModel


class NativeSourceScientistPolicy(PolicyBase):
    def __init__(self, root, output, service, guard):
        super().__init__(PolicyCfg())
        output = Path(output)
        self.pending, self.starts, self.resets, self.last_base = None, [], [], None
        model = NativeCPUModel(service, output/'model-wire', root=root, guard=guard, timeout=1800)
        self.actor = source_actor(model, output/'actor.json')

    def reset(self, env_ids=None):
        # Native auto-reset may already have zeroed the current action buffer.
        # The retained apply-time ledger, not those zeros or the requested
        # choice alone, proves which action was actually consumed.
        if self.pending is not None:
            if self.last_base is None:
                raise RuntimeError('A reset cannot discard an unacknowledged model request')
            self.acknowledge(self.last_base)
        self.resets.append(None if env_ids is None else env_ids.cpu().tolist())

    def workflow(self, base):
        if base.num_envs != 1:
            raise RuntimeError('Bounded native source scientist owns exactly one laboratory')
        workflow = base.furnished_workflow
        if not isinstance(workflow, InteractiveSourceWorkflow) or not workflow.explicit_control:
            raise RuntimeError('Native source scientist requires the explicit source workflow')
        return workflow

    def context(self, base):
        workflow = self.workflow(base)
        return dict(world=0, event_count=len(workflow.report['worlds'][0]['events']),
                    step=int(base._sim_step_counter), observation=deepcopy(workflow.observe(0)))

    def acknowledge(self, base):
        if self.pending is None:
            return
        workflow = self.workflow(base)
        decision, start, buffer_start = self.pending
        row = self.actor.record['decisions'][decision]
        decimation = base.cfg.decimation
        if (type(decimation) is not int or decimation < 1
                or int(base._sim_step_counter) != row['step_before']+decimation):
            raise RuntimeError('A model choice must be acknowledged after exactly one actual native control step')
        new = workflow.report['scientific_actions'][start:]
        consumed = workflow.report.get('native_source_action_buffers', [])[buffer_start:]
        if len(consumed) != 1:
            raise RuntimeError('One actual apply-time native consumption record is required')
        consumed = deepcopy(consumed[0]); actual = consumed.get('raw_actions')
        if (actual != [[float(row['choice'])]] or consumed.get('processed_actions') != actual
                or consumed.get('scientific_action_start') != start
                or consumed.get('scientific_action_end') != start+len(new)
                or consumed.get('step') != row['step_before']
                or consumed.get('sdk_step') != row['step_before']+1):
            raise RuntimeError('Consumed native buffers/request boundaries differ from the model choice')
        if row['choice'] == 0:
            if new:
                raise RuntimeError('Idle model choice inserted a scientific request')
            receipt = dict(world=0, epoch=row['epoch'], code=0, status='idle',
                           step=consumed['step'], event_count=row['event_count'])
        else:
            if len(new) != 1:
                raise RuntimeError('Model choice must deliver exactly one actual native request')
            receipt = deepcopy(new[0])
        receipt['native_action_buffer'] = actual
        receipt['native_consumption'] = consumed
        self.actor.delivered(decision, receipt)
        self.pending = None

    def get_action(self, env, observation):
        base = env.unwrapped
        self.last_base = base
        self.workflow(base)
        self.acknowledge(base)
        action = torch.zeros((1, 1), device=base.device)
        if not bool(base.active_episode_mask[0]):
            return action
        context = self.context(base); public = context['observation']
        if public['terminal'] or not (public['ready_to_start'] or public['awaiting_action']):
            return action
        choice = self.actor.choose(context, lambda: self.context(base))
        decision = len(self.actor.record['decisions'])-1
        self.pending = (decision, len(base.furnished_workflow.report['scientific_actions']),
                        len(base.furnished_workflow.report.get('native_source_action_buffers', [])))
        action[0, 0] = choice
        if choice == 1:
            self.starts.append(dict(step=int(base._sim_step_counter), worlds=[0],
                                    request_id=self.actor.record['decisions'][decision]['request_id']))
        return action

    def finish(self, base, status):
        self.acknowledge(base)
        self.actor.finish(status)
