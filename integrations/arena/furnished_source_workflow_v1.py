"""Native published-source workflow with actual pre-controller mass provisioning.

The generic rigid motor machine receives an explicit measurement domain and
instrument factory before construction. No legacy elastic controller/instrument
is instantiated and replaced. Scientific decisions are either a declared
engineering-reference plan or explicit source-domain skill requests.
"""
from copy import deepcopy
from pathlib import Path
import torch
from isaaclab.managers import ActionTerm, ActionTermCfg, ObservationTermCfg, ObservationGroupCfg, TerminationTermCfg
from isaaclab.utils import configclass
from isaaclab_arena.tasks.task_base import TaskBase
from isaaclab_arena.tasks.task_termination_cfg import TaskTerminationCfg
from isaaclab_arena.progress_tracking.completion_criteria import CompletionCriteria
from integrations.arena.furnished_scientific_core_v1 import NativeScientificWorkflow
from integrations.arena.furnished_workflow_scene_v3 import configuration as declared_configuration, validate_native_scene
from labenv.native_array_readback_v1 import tensor
from labenv.native_dynamics import provision
from labenv.native_specimens import verify_dynamics_readback
from labenv.native_measurement_domain_v1 import verify_handling_geometry
from labenv.native_source_skill_protocol_v1 import (SKILLS, decode_skill, refusal, public_state, vector_schema,
    vector_observation, validate_world, acknowledge, complete_operation, terminal_kind)
from labenv.native_stop_contract_v1 import can_stop, stop_requested


class SourceWorkflow(NativeScientificWorkflow):
    explicit_control = False
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.report['scientific_control'] = 'Predeclared engineering-reference source plan; not a model-selected diagnostic'
        self.report['public_observation_contract'] = vector_schema(self.network)
        self.report['deposit_contact_threshold_N'] = .005
        self.report['training_reward_enabled'] = False
    def observe(self, world):
        validate_world(world, self.n)
        value = public_state(self.states[world], self.report['worlds'][world]['events'], self.network, self.measurement_domain)
        if not self.explicit_control:
            value['actions'] = [dict(id=0, name='idle'), dict(id=1, name='start_declared_reference_plan')]
        return value


class InteractiveSourceWorkflow(SourceWorkflow):
    explicit_control = True
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.report['scientific_actions'] = []
        self.report['public_observation_contract']=vector_schema(self.network)
        self.report['scientific_control'] = 'Explicit native per-world skill requests; no automatic scientific plan or diagnostic recovery'

    def reset(self, env_ids):
        ids=list(range(self.n))if env_ids is None else tensor(env_ids).cpu().tolist()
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
        return public_state(self.states[world], self.report['worlds'][world]['events'], self.network, self.measurement_domain)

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

class SourceWorkflowAction(ActionTerm):
    def __init__(self, cfg, env):
        super().__init__(cfg, env)
        self.explicit = cfg.interactive
        self._raw = torch.zeros((env.num_envs, 1), device=env.device)
        self._processed = self._raw.clone(); self.pending = False
        contract = cfg.instrument_factory.contract
        if (len(contract['bindings']) != env.num_envs
                or cfg.measurement_domain.specimens != contract['native_specimens']['specimens']
                or Path(cfg.measurement_domain.output).resolve() != Path(cfg.output).resolve()):
            raise ValueError('Factory, domain, actual world count and output must bind the same private source specimens')
        registration = validate_native_scene(env, cfg.network)
        # Actual model properties are assigned BEFORE the controller/factory
        # exists and before any delivery action. Configuration flags are not readbacks.
        metadata = provision(env.scene['sample'], contract['masses_kg'], contract['inertias_kg_m2'], env.device, cfg.output)
        masses = tensor(env.scene['sample'].root_view.get_masses()).reshape(env.num_envs).cpu().tolist()
        inertias = tensor(env.scene['sample'].root_view.get_inertias()).reshape(env.num_envs, 9).cpu().tolist()
        verify_dynamics_readback(masses, inertias, contract['masses_kg'], contract['inertias_kg_m2'])
        com_poses = tensor(env.scene['sample'].root_view.get_coms()).reshape(env.num_envs, 7).cpu().tolist()
        from pxr import UsdGeom
        stage_units = float(UsdGeom.GetStageMetersPerUnit(env.sim.stage))
        if stage_units != 1.:
            raise ValueError('Source handling geometry requires actual meter-authored native units')
        dimensions = []
        for i in range(env.num_envs):
            prim=env.sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/PickSample')
            if not prim.IsA(UsdGeom.Cube) or float(UsdGeom.Cube(prim).GetSizeAttr().Get()) != 1.:
                raise ValueError('Source handling inertia requires its declared unit-cube collision proxy')
            dimensions.append([float(v) for v in prim.GetAttribute('xformOp:scale').Get()])
        verify_handling_geometry(dimensions, com_poses, env.num_envs)
        workflow_class = InteractiveSourceWorkflow if self.explicit else SourceWorkflow
        env.furnished_workflow = workflow_class(env, cfg.network, cfg.output, cfg.plan,
            instrument_factory=cfg.instrument_factory, measurement_domain=cfg.measurement_domain)
        env.furnished_workflow.report['native_scene_registration'] = registration
        env.furnished_workflow.report['native_source_action_buffers'] = []
        env.furnished_workflow.report['native_source_dynamics'] = dict(**metadata,
            actual_body_mass_kg=masses, actual_body_inertia_kg_m2=inertias,
            expected_body_mass_kg=contract['masses_kg'], expected_body_inertia_kg_m2=contract['inertias_kg_m2'],
            actual_center_of_mass_and_principal_axes_pose_m_xyzw=com_poses,
            actual_handling_dimensions_m=dimensions,
            native_stage_meters_per_unit=stage_units, native_collision_proxy='USD unit cube with declared meter scales',
            com_frame_scope='Native body-local COM and principal-axis pose; centered COM verified, principal axes are not assumed identity after diagonalization',
            provisioned_before_workflow_construction=True)
    @property
    def action_dim(self): return 1
    @property
    def raw_actions(self): return self._raw
    @property
    def processed_actions(self): return self._processed
    def process_actions(self, actions):
        maximum = len(SKILLS)-1 if self.explicit else 1
        if (actions.shape != self._raw.shape or not bool(torch.isfinite(actions).all())
                or not bool(((actions == actions.round()) & (actions >= 0) & (actions <= maximum)).all())):
            raise ValueError('Exact registered source-domain action required for each native world')
        self._raw[:] = actions; self._processed[:] = actions; self.pending = True
    def apply_actions(self):
        if self.pending:
            raw = self._raw.detach().cpu().tolist()
            processed = self._processed.detach().cpu().tolist()
            for world, row in enumerate(self._processed.cpu().tolist()):
                workflow = self._env.furnished_workflow
                if self.explicit:
                    state = workflow.states[world]
                    # Keep consumed model requests across native auto-reset,
                    # including idle at a released decision boundary. Ordinary
                    # motor-integration idles do not inflate this evidence log.
                    retain = int(row[0]) != 0 or bool(state.get('ready') or state.get('awaiting_action'))
                    start = len(workflow.report['scientific_actions'])
                    epoch = state['epoch']
                    workflow.request(world, int(row[0]))
                    if retain:
                        workflow.report['native_source_action_buffers'].append(dict(
                            step=int(self._env._sim_step_counter)-1, sdk_step=int(self._env._sim_step_counter),
                            world=world, epoch=epoch,
                            code=int(row[0]), raw_actions=raw, processed_actions=processed,
                            scientific_action_start=start,
                            scientific_action_end=len(workflow.report['scientific_actions'])))
                elif row[0] == 1: workflow.start(world)
            self.pending = False
        self._env.furnished_workflow.apply()
    def reset(self, env_ids=None):
        ids = slice(None) if env_ids is None else env_ids
        self._raw[ids] = 0; self._processed[ids] = 0


@configclass
class SourceWorkflowActionCfg(ActionTermCfg):
    class_type: type = SourceWorkflowAction
    asset_name: str = 'robot'
    network: dict = None
    output: str = ''
    plan: dict = None
    instrument_factory: object = None
    measurement_domain: object = None
    interactive: bool = False


def observations(env):
    workflow = env.furnished_workflow
    rows = [vector_observation(workflow.observe(i), workflow.network) for i in range(env.num_envs)]
    return torch.tensor(rows, device=env.device, dtype=torch.float32)


@configclass
class SourceObservationGroup(ObservationGroupCfg):
    workflow = ObservationTermCfg(func=observations)
    concatenate_terms: bool = False
    enable_corruption: bool = False


@configclass
class SourceObservations:
    policy: SourceObservationGroup = SourceObservationGroup()


@configclass
class NeutralSourceRewards:
    # Empty native RewardManager: this version makes no source-aware RL claim.
    pass


def configuration(template, network, output, plan, *, instrument_factory, measurement_domain, interactive=False, reward_configure=None):
    if type(interactive) is not bool or not callable(instrument_factory):
        raise ValueError('Explicit controller mode and source instrument factory required')
    if reward_configure is not None:
        raise ValueError('Source-aware rewards require a separately implemented and qualified adapter; elastic rewards cannot be reused')
    # Reuse declared geometry, contacts, actuators and reset plumbing only.
    base_task, configure_base = declared_configuration(template, network, output, plan)
    def valid(env):
        return torch.tensor([terminal_kind(s)=='valid_archive' for s in env.furnished_workflow.states],device=env.device,dtype=torch.bool)
    def invalid(env):
        return torch.tensor([terminal_kind(s)=='invalid_science' for s in env.furnished_workflow.states],device=env.device,dtype=torch.bool)
    def unresolved(env):
        return torch.tensor([terminal_kind(s)=='unresolved' for s in env.furnished_workflow.states],device=env.device,dtype=torch.bool)
    class SourceTask(TaskBase):
        def __init__(self):
            super().__init__(episode_length_s=1200.,task_description='Physically handle and weigh an identified specimen, retrieve its published compression record, and protect the scientific interpretation. No fresh compression response is simulated.')
        def get_scene_cfg(self): return base_task.get_scene_cfg()
        def get_events_cfg(self): return base_task.get_events_cfg()
        def get_termination_cfg(self):
            return TaskTerminationCfg(timeout_s=1200.,success=[CompletionCriteria(name='archived_scientifically_valid',predicate_sequence=[valid])],
                failures={'invalid_science':TerminationTermCfg(func=invalid),'unresolved':TerminationTermCfg(func=unresolved)})
        def get_metrics(self): return base_task.get_metrics()
        def get_mimic_env_cfg(self, arm_mode): return None
    def configure(cfg):
        cfg = configure_base(cfg)
        cfg.actions.laboratory = SourceWorkflowActionCfg(network=network,output=str(output),plan=plan,
            instrument_factory=instrument_factory,measurement_domain=measurement_domain,interactive=interactive)
        cfg.observations = SourceObservations()
        cfg.rewards = NeutralSourceRewards()
        return cfg
    return SourceTask(), configure
