"""Declared engineering-only native boundary/reset/reward exercise.

There is no scientific acquisition, model decision, material response or
successful experimental workflow in this fixture. Every action is declared.
"""
from copy import deepcopy

SCHEDULE = ((2, 2), (9, 0), (0, 0), (0, 9), (0, 0), (9, 0), (0, 0), (0, 9), (0, 0))
SDK_MODULES = (
    'isaaclab_arena.environments.isaaclab_arena_manager_based_env',
    'isaaclab_arena.environments.arena_env_builder',
    'isaaclab_arena.evaluation.policy_runner',
    'isaaclab.envs.manager_based_rl_env',
)
SDK_PATHS = (
    'vendor/IsaacLab-Arena/isaaclab_arena/environments/isaaclab_arena_manager_based_env.py',
    'vendor/IsaacLab-Arena/isaaclab_arena/environments/arena_env_builder.py',
    'vendor/IsaacLab-Arena/isaaclab_arena/evaluation/policy_runner.py',
    'vendor/IsaacLab-Arena/submodules/IsaacLab/source/isaaclab/isaaclab/envs/manager_based_rl_env.py',
)
PLAN = dict(schema_version='native-scientific-plan-1', commands=[dict(action='weigh')])


class DisabledUnusedAssay:
    """Explicit unavailable provider: it cannot invent a physical response."""
    def __init__(self, **kwargs):
        self.render_requests = []
        self.resets = []
        self.calls = []

    def reset(self, world):
        self.resets.append(world)

    def handle(self, *args, **kwargs):
        self.calls.append(dict(operation='handle'))
        raise RuntimeError('Scientific assay disabled in native boundary-only lifecycle fixture')

    def solve(self, *args, **kwargs):
        self.calls.append(dict(operation='solve'))
        raise RuntimeError('Scientific assay disabled in native boundary-only lifecycle fixture')

    def report(self):
        return dict(provider='DisabledUnusedAssay', reset_worlds=list(self.resets), calls=deepcopy(self.calls),
            scientific_response_available=False, measurement_generated=False,
            scope='Explicit absent instrument; handle/solve raise, never return substitute data')


def snapshot(base):
    """Actual post-step SDK/controller/ledger state; not an agent observation."""
    from integrations.arena.furnished_workflow_core_v2 import tensor
    workflow = base.furnished_workflow
    term = base.reward_manager.get_term_cfg('experiment_utility').func
    return dict(step=int(base._sim_step_counter),
        active=base.active_episode_mask.cpu().tolist(),
        completed_episode_count=int(base.completed_episode_count),
        reset_env_ids=base.reset_env_ids.cpu().tolist(),
        states=[{k:deepcopy(s.get(k)) for k in ('epoch','ready','done','running','unresolved',
            'awaiting_action','mass','assay','accepted','support_revision','last_action_result')} for s in workflow.states],
        public=[workflow.observe(i) for i in range(base.num_envs)],
        event_counts=[len(row['events']) for row in workflow.report['worlds']],
        reward_ledger=deepcopy(term.ledger.states), reward_pending_reset=sorted(term.ledger.pending_reset),
        physical=workflow.physical_snapshot(),
        joints=tensor(workflow.robot.data.joint_pos).cpu().tolist(),
        root_view_mass_kg=tensor(workflow.sample.root_view.get_masses()).reshape(-1).cpu().tolist(),
        root_view_inertia_kg_m2=tensor(workflow.sample.root_view.get_inertias()).reshape(-1,9).cpu().tolist())
