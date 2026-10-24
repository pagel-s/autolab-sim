"""Declared native scene with an explicit device factory and optional rewards.

The source-frozen v3 geometry, all nineteen contact sensors, registration checks,
reset events, observations and termination criteria are retained. A factory is
supplied before constructing the ActionTerm; no existing controller is replaced.
This module does not select or qualify a numerical profile.
"""
from isaaclab.utils import configclass

from integrations.arena.furnished_workflow_core_v2 import NativeWorkflowAction, NativeWorkflowActionCfg
from integrations.arena.furnished_workflow_scene_v3 import configuration as declared_configuration
from integrations.arena.furnished_workflow_scene_v3 import validate_native_scene, NativeWorkflowReferencePolicy


class VerifiedFactoryAction(NativeWorkflowAction):
    def __init__(self, cfg, env):
        registration = validate_native_scene(env, cfg.network)
        super().__init__(cfg, env)
        env.furnished_workflow.report['native_scene_registration'] = registration
        env.furnished_workflow.report['instrument_dependency'] = 'Explicit constructor factory; no runtime method replacement'


@configclass
class VerifiedFactoryActionCfg(NativeWorkflowActionCfg):
    class_type: type = VerifiedFactoryAction


def configuration(template, network, output, plan, *, instrument_factory, reward_configure=None):
    if not callable(instrument_factory):
        raise ValueError('Native scene requires an explicit instrument factory')
    if reward_configure is not None and not callable(reward_configure):
        raise ValueError('Optional reward configuration must be callable')
    task, configure_declared = declared_configuration(template, network, output, plan)

    def configure(cfg):
        cfg = configure_declared(cfg)
        cfg.actions.laboratory = VerifiedFactoryActionCfg(
            network=network, output=str(output), plan=plan, instrument_factory=instrument_factory)
        if reward_configure is not None:
            cfg = reward_configure(cfg)
        return cfg

    return task, configure
