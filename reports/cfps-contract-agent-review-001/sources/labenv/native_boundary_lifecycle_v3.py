"""Boundary fixture v3: explicit native root-view array readout, same schedule.

The complete unused constructor plan, nine declared actions, physical controller,
reward contract and independent lifecycle oracle are unchanged from v2. This
adapter observes genuine Warp root-view arrays without assuming Tensor.cpu().
"""
from copy import deepcopy
from .native_boundary_lifecycle_v2 import (
    PLAN, SCHEDULE, SDK_MODULES, SDK_PATHS, DisabledUnusedAssay,
    validate_unused_plan, close_application)
from .native_array_readback_v1 import tensor, array_type


def snapshot(base):
    workflow = base.furnished_workflow
    term = base.reward_manager.get_term_cfg('experiment_utility').func
    masses = workflow.sample.root_view.get_masses()
    inertias = workflow.sample.root_view.get_inertias()
    return dict(step=int(base._sim_step_counter),
        active=tensor(base.active_episode_mask).cpu().tolist(),
        completed_episode_count=int(base.completed_episode_count),
        reset_env_ids=tensor(base.reset_env_ids).cpu().tolist(),
        states=[{k: deepcopy(s.get(k)) for k in ('epoch', 'ready', 'done', 'running', 'unresolved',
            'awaiting_action', 'mass', 'assay', 'accepted', 'support_revision', 'last_action_result')}
            for s in workflow.states],
        public=[workflow.observe(i) for i in range(base.num_envs)],
        event_counts=[len(row['events']) for row in workflow.report['worlds']],
        reward_ledger=deepcopy(term.ledger.states), reward_pending_reset=sorted(term.ledger.pending_reset),
        physical=workflow.physical_snapshot(),
        joints=tensor(workflow.robot.data.joint_pos).cpu().tolist(),
        root_view_mass_kg=tensor(masses).reshape(-1).cpu().tolist(),
        root_view_inertia_kg_m2=tensor(inertias).reshape(-1, 9).cpu().tolist(),
        actual_root_view_readback_types=dict(masses=array_type(masses), inertias=array_type(inertias),
            active_episode_mask=array_type(base.active_episode_mask), reset_env_ids=array_type(base.reset_env_ids),
            adapter='labenv.native_array_readback_v1.tensor'))
