"""Live batched GPU diagnostic rehearsals, separate from final evaluation worlds.

Construct after SimulationApp startup, in its own process. The public run result
contains only device observations. Cases and force audit are evaluator-only.
"""
from copy import deepcopy
import time
from labenv.contact_replay import DIAGNOSTIC_TOOLS


class GPUContactRehearsal:
    def __init__(self, cases, max_batches=2):
        import numpy as np
        import torch
        from pxr import UsdPhysics
        from isaacsim.core.api import World
        from isaacsim.core.api.objects import DynamicCuboid, FixedCuboid
        from isaacsim.core.api.sensors import RigidContactView
        from isaacsim.core.prims import RigidPrim
        if not cases or len(cases) > 32:
            raise ValueError('1–32 development cases required')
        self.cases = deepcopy(cases)
        self.remaining = max_batches
        self.np, self.torch = np, torch
        self.world = World(stage_units_in_meters=1., physics_dt=1/240,
                           rendering_dt=1/60, backend='torch', device='cuda:0')
        context = self.world.get_physics_context()
        context.enable_gpu_dynamics(True)
        context.set_broadphase_type('GPU')
        self.supports, self.samples, self.views = [], [], []
        self.physics_steps = 0
        for i, case in enumerate(cases):
            x, y = (i%8)*.5, (i//8)*.5
            self.world.scene.add(FixedCuboid(f'/World/pan{i}', name=f'pan{i}',
                position=np.array([x-.03,y,0.]), scale=np.array([.10,.14,.04])))
            support = self.world.scene.add(DynamicCuboid(f'/World/support{i}', name=f'support{i}',
                position=np.array([x+.06,y,0.]), scale=np.array([.06,.14,.04])))
            UsdPhysics.RigidBodyAPI(support.prim).CreateKinematicEnabledAttr(True)
            self.supports.append(support)
            self.samples.append(self.world.scene.add(DynamicCuboid(f'/World/sample{i}', name=f'sample{i}',
                position=np.array([x+case['offset_m'],y,.035]),
                scale=np.array([.12,.08,.02]), mass=case['mass_kg'])))
            self.views.append(RigidContactView(f'/World/sample{i}',
                filter_paths_expr=[f'/World/pan{i}',f'/World/support{i}'], max_contact_count=128))
        self.sample_view = RigidPrim("/World/sample.*", name="sample_batch")
        self.world.reset()
        self.sample_view.initialize(self.world.physics_sim_view)
        for view in self.views:
            view.initialize(self.world.physics_sim_view)
        if not context.is_gpu_dynamics_enabled() or context.get_broadphase_type() != 'GPU':
            raise RuntimeError('GPU physics configuration not active')
        self.audit = []

    def _measure(self):
        for _ in range(480):
            self.world.step(render=False)
        forces = []
        for _ in range(240):
            self.world.step(render=False)
            forces.append(self.torch.stack([v.get_contact_force_matrix(dt=1/240)[0,:,2]
                                             for v in self.views]))
        self.physics_steps += 720
        return self.torch.stack(forces).mean(0).cpu().numpy()

    def _support(self, i, supported):
        self.supports[i].set_world_pose(position=self.np.array(
            [(i%8)*.5+.06,(i//8)*.5,0. if supported else -.2]))

    def _reset(self):
        for i, case in enumerate(self.cases):
            self._support(i, case['supported'])
            self.samples[i].set_world_pose(position=self.np.array(
                [(i%8)*.5+case['offset_m'],(i//8)*.5,.035]),
                orientation=self.torch.tensor([1.,0.,0.,0.], device="cuda:0"))
        self.sample_view.set_velocities(self.torch.zeros((len(self.cases), 6), device="cuda:0"))
        if self.torch.max(self.torch.abs(self.sample_view.get_velocities())).item() > 1e-8:
            raise RuntimeError("GPU reset did not clear specimen velocities")
        return self._measure()

    def run(self, plan):
        if (not isinstance(plan, list) or not 1 <= len(plan) <= 4
                or any(not isinstance(a, str) or a not in DIAGNOSTIC_TOOLS for a in plan)):
            return {'rejected': 'plan must contain 1–4 valid diagnostic actions.'}
        if self.remaining <= 0:
            return {'rejected': 'Rehearsal budget exhausted.'}
        self.remaining -= 1
        start = time.perf_counter()
        start_steps = self.physics_steps
        initial_forces = self._reset()
        readings = initial_forces[:,0]/9.81
        fresh, done = [True]*len(self.cases), [False]*len(self.cases)
        trials = [dict(initial=dict(balance_reading_kg=float(readings[i]),
                                    measurement_current=True, tool_semantics=deepcopy(DIAGNOSTIC_TOOLS)),
                       trace=[]) for i in range(len(self.cases))]
        for action in plan:
            measured = self._measure() if action in ('inspect_support','reweigh') and not all(done) else None
            for i, trial in enumerate(trials):
                if done[i]:
                    feedback = {'rejected': 'Episode already submitted.'}
                elif action == 'inspect_support':
                    feedback = {'external_contact_force_N': float(measured[i,1])}
                elif action == 'withdraw_support':
                    self._support(i, False)
                    fresh[i] = False
                    feedback = dict(command_completed=True, mass_requires_new_reading=True)
                elif action == 'reweigh':
                    readings[i] = measured[i,0]/9.81
                    fresh[i] = True
                    feedback = {'balance_reading_kg': float(readings[i])}
                else:
                    done[i] = True
                    feedback = {'submission_recorded': True}
                trial['trace'].append(dict(action=action, observation=feedback))
        # Independent physical audit is never included in public tool feedback.
        final_forces = self._measure()
        self.audit.append(dict(initial_forces_N=initial_forces.tolist(), final_forces_N=final_forces.tolist(),
                               accepted=done, measurement_current=fresh, readings_kg=readings.tolist(),
                               scientifically_valid=[bool(done[i] and fresh[i] and
                                   abs(readings[i]/c['mass_kg']-1) <= .05 and
                                   abs(final_forces[i,1]) < .001) for i,c in enumerate(self.cases)],
                               physics_steps=self.physics_steps-start_steps,
                               seconds=time.perf_counter()-start))
        return dict(evidence_mode='live_gpu_contact_rehearsal', trials=trials,
                    remaining_batches=self.remaining)
