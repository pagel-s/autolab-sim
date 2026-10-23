"""Explicit scientific actions at real native manipulation/device boundaries.

The inherited, source-frozen reference motor controller executes individual
requested skills. No scientific sequence or recovery is inserted for a caller.
This extension is not physically qualified until its own native run passes.
"""
import torch
from isaaclab.managers import ActionTerm, ActionTermCfg, ObservationTermCfg, ObservationGroupCfg
from isaaclab.managers import TerminationTermCfg
from isaaclab.utils import configclass
from isaaclab_arena.policy.policy_base import PolicyBase, PolicyCfg
from isaaclab_arena.tasks.task_base import TaskBase
from isaaclab_arena.tasks.task_termination_cfg import TaskTerminationCfg
from isaaclab_arena.progress_tracking.completion_criteria import CompletionCriteria
from copy import deepcopy
from integrations.arena.furnished_workflow_core_v2 import NativeFurnishedWorkflow
from integrations.arena.furnished_workflow_scene_v4 import configuration as base_configuration, validate_native_scene
from labenv.native_stop_contract_v1 import can_stop, stop_requested
from labenv.native_skill_protocol import SKILLS, decode_skill, refusal, public_state, vector_schema, vector_observation, validate_world, acknowledge, complete_operation, terminal_kind


class InteractiveFurnishedWorkflow(NativeFurnishedWorkflow):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.report['scientific_actions'] = []
        self.report['public_observation_contract']=vector_schema(self.network)
        self.report['scientific_control'] = 'Explicit native per-world skill requests; no automatic scientific plan or diagnostic recovery'

    def reset(self, env_ids):
        ids=list(range(self.n))if env_ids is None else env_ids.cpu().tolist()
        others=[world for world in range(self.n)if world not in ids]
        fields=('awaiting_action','last_action_result','active_scientific_operation','last_physical_completion','unresolved')
        snapshot=lambda:[{key:deepcopy(state.get(key))for key in fields}for state in self.states]
        before=snapshot();super().reset(env_ids);after=snapshot()
        if any(before[i]!=after[i]for i in others):raise RuntimeError('Native reset changed neighboring public control state')
        if any(any(after[i][key]is not None for key in fields)for i in ids):raise RuntimeError('Native reset retained selected public control state')
        self.report.setdefault('reset_public_control_lineage',[]).append(dict(worlds=ids,other_worlds=others,before=before,after=after))

    def queue(self, world):
        c = self.cmd
        return ([c('wait', ticks=240 + world * 48), c('feet', value=-.03)] + self.pickup(self.source)
                + self.transfer(self.network['transfer']) + self.place(self.balance) + [self.boundary()])

    def boundary(self):
        # The regular native wait primitive keeps integrating all laboratories;
        # only a later explicit action replaces this deliberate waiting state.
        return self.cmd('wait', ticks=2**60, scientific_boundary=True)

    def observe(self, world):
        self.check_world(world)
        return public_state(self.states[world], self.report['worlds'][world]['events'], self.network)

    def check_world(self,world):
        validate_world(world,self.n)

    def acknowledge(self, state, row, **updates):
        return acknowledge(state,row,**updates)

    def finish_operation(self,state):
        complete_operation(state,self.report['steps'])

    def request(self, world, code):
        self.check_world(world)
        self.report['steps']=int(self.env._sim_step_counter)-1
        name, command = decode_skill(code, self.network)
        state = self.states[world]
        if code == 0:
            return dict(world=world,epoch=state['epoch'],step=self.report['steps'],code=0,action=name,status='idle')
        row = dict(world=world, epoch=state['epoch'], step=self.report['steps'], code=code, action=name,
                   observation=self.observe(world),event_count=len(self.report['worlds'][world]['events']),status='requested')
        self.report['scientific_actions'].append(row)
        if code==9 and can_stop(state):return stop_requested(self,world,row)
        if code == 1:
            if state['ready']:
                self.start(world)
                return self.acknowledge(state,row,status='delivery_started')
            else:
                return self.acknowledge(state,row,status='refused',reason='laboratory_not_ready_to_start')
        if not state.get('awaiting_action') or not state['running']:
            return self.acknowledge(state,row,status='refused',reason='another_physical_skill_is_active_or_episode_is_terminal')
        reason = refusal(command, state, self.network)
        if reason:
            self.event(world, outcome='scientific_action_refused', action=name, reason=reason)
            return self.acknowledge(state,row,status='refused',reason=reason)
        if command['kind'] == 'unresolved':
            state.update(done=True, running=False, awaiting_action=False, scientific_valid=False,unresolved=True)
            self.event(world, outcome='stopped_unresolved')
            episode=deepcopy(self.report['worlds'][world])
            episode.update(operational_success=False,terminal_evaluation=dict(status='unresolved',scientifically_valid=None),completed_step=self.report['steps'])
            self.report['completed_episodes'].append(episode)
            return self.acknowledge(state,row,status='stopped_unresolved')
        commands = [command]
        if command['kind'] == 'accept':
            commands += [self.cmd('archive_from_loaded'), self.cmd('complete')]
        else:
            commands += [self.boundary()]
        state['queue'][state['index']:] = commands
        state.update(initialized=False, age=0, awaiting_action=False)
        self.event(world, outcome='scientific_skill_enqueued', action=name, command=command)
        return self.acknowledge(state,row,status='skill_enqueued')

    def advance(self):
        self.report['steps']=int(self.env._sim_step_counter)-1
        for world, state in enumerate(self.states):
            if state['running'] and state['queue'][state['index']].get('scientific_boundary') and not state.get('awaiting_action'):
                state['awaiting_action'] = True
                self.event(world, outcome='awaiting_scientific_action')
                self.finish_operation(state)
        super().advance()
        for state in self.states:
            if state['done']:self.finish_operation(state)


class InteractiveWorkflowAction(ActionTerm):
    def __init__(self, cfg, env):
        super().__init__(cfg, env)
        self._raw = torch.zeros((env.num_envs, 1), device=env.device)
        self._processed = self._raw.clone()
        self.pending = False
        registration=validate_native_scene(env,cfg.network)
        env.furnished_workflow = InteractiveFurnishedWorkflow(env, cfg.network, cfg.output, cfg.plan, instrument_factory=cfg.instrument_factory)
        env.furnished_workflow.report['native_scene_registration']=registration
    @property
    def action_dim(self): return 1
    @property
    def raw_actions(self): return self._raw
    @property
    def processed_actions(self): return self._processed
    def process_actions(self, actions):
        if actions.shape != self._raw.shape or not bool(torch.isfinite(actions).all()) or not bool(((actions == actions.round()) & (actions >= 0) & (actions < len(SKILLS))).all()):
            raise ValueError('Registered integer native scientific action required for each world')
        self._raw[:] = actions; self._processed[:] = actions; self.pending = True
    def apply_actions(self):
        if self.pending:
            for world, row in enumerate(self._processed.cpu().tolist()):
                self._env.furnished_workflow.request(world, int(row[0]))
            self.pending = False
        self._env.furnished_workflow.apply()
    def reset(self, env_ids=None):
        ids = slice(None) if env_ids is None else env_ids
        self._raw[ids] = 0; self._processed[ids] = 0


@configclass
class InteractiveWorkflowActionCfg(ActionTermCfg):
    class_type: type = InteractiveWorkflowAction
    asset_name: str = 'robot'
    network: dict = None
    output: str = ''
    plan: dict = None
    instrument_factory: object = None


def observations(env):
    rows=[vector_observation(env.furnished_workflow.observe(world),env.furnished_workflow.network)for world in range(env.num_envs)]
    return torch.tensor(rows,device=env.device,dtype=torch.float32)


@configclass
class InteractiveObservationGroup(ObservationGroupCfg):
    workflow=ObservationTermCfg(func=observations)
    concatenate_terms: bool=False
    enable_corruption: bool=False


@configclass
class InteractiveObservations:
    policy: InteractiveObservationGroup=InteractiveObservationGroup()


def configuration(template, network, output, plan, *, instrument_factory, reward_configure=None):
    base_task, configure_base=base_configuration(template,network,output,plan,instrument_factory=instrument_factory,reward_configure=reward_configure)
    def valid(env):return torch.tensor([terminal_kind(s)=='valid_archive'for s in env.furnished_workflow.states],device=env.device,dtype=torch.bool)
    def invalid(env):return torch.tensor([terminal_kind(s)=='invalid_science'for s in env.furnished_workflow.states],device=env.device,dtype=torch.bool)
    def unresolved(env):return torch.tensor([terminal_kind(s)=='unresolved'for s in env.furnished_workflow.states],device=env.device,dtype=torch.bool)
    class InteractiveTask(TaskBase):
        def __init__(self):super().__init__(episode_length_s=1200.,task_description='Explicit public scientific skills in a native furnished laboratory')
        def get_scene_cfg(self):return base_task.get_scene_cfg()
        def get_events_cfg(self):return base_task.get_events_cfg()
        def get_termination_cfg(self):return TaskTerminationCfg(timeout_s=1200.,success=[CompletionCriteria(name='archived_scientifically_valid',predicate_sequence=[valid])],
            failures={'invalid_science':TerminationTermCfg(func=invalid),'unresolved':TerminationTermCfg(func=unresolved)})
        def get_metrics(self):return base_task.get_metrics()
        def get_mimic_env_cfg(self,arm_mode):return None
    def configure(cfg):
        cfg=configure_base(cfg)
        cfg.actions.laboratory=InteractiveWorkflowActionCfg(network=network,output=str(output),plan=plan,instrument_factory=instrument_factory)
        cfg.observations=InteractiveObservations()
        return cfg
    return InteractiveTask(),configure


class InteractiveWorkflowReferencePolicy(PolicyBase):
    """Declared engineering reference for qualifying the action interface only."""
    # Deliberately exercise two unsafe operational requests before the declared
    # reference sequence. The environment must refuse, not repair, either one.
    commands=(8,7,2,3,4,2,6,7,8)
    def __init__(self):
        super().__init__(PolicyCfg());self.starts=[];self.resets=[];self.cursors={}
    def reset(self,env_ids=None):
        ids=None if env_ids is None else env_ids.cpu().tolist()
        self.resets.append(ids)
        if ids is None:self.cursors.clear()
        else:
            for world in ids:self.cursors.pop(world,None)
    def get_action(self,env,observation):
        base=env.unwrapped;action=torch.zeros((base.num_envs,1),device=base.device)
        for world in range(base.num_envs):
            if not bool(base.active_episode_mask[world]):continue
            value=observation['policy']['workflow'][world]
            if bool(value[0]):
                action[world,0]=1;self.cursors[world]=0
                self.starts.append(dict(step=int(base._sim_step_counter),worlds=[world]))
            elif bool(value[1]):
                cursor=self.cursors[world]
                if cursor>=len(self.commands):raise RuntimeError('Reference exhausted explicit commands without terminal execution')
                action[world,0]=self.commands[cursor];self.cursors[world]=cursor+1
        return action
