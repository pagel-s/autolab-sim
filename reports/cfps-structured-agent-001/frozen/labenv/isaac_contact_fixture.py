"""Live Isaac balance fixture with a scripted retractable support.

No robot arm is implied: withdrawal moves a fixture actuator in the simulator.
Import and construct only after SimulationApp has started.
"""
from labenv.contact_replay import ContactReplay


class IsaacContactFixture:
    def __init__(self):
        import numpy as np
        from isaacsim.core.api import World
        from isaacsim.core.api.objects import DynamicCuboid, FixedCuboid
        from isaacsim.core.api.sensors import RigidContactView
        self.np = np
        self.world = World(stage_units_in_meters=1., physics_dt=1/240,
                           rendering_dt=1/60)
        self.world.scene.add(FixedCuboid(
            "/World/pan", name="pan", position=np.array([-.03, 0, 0]),
            scale=np.array([.10, .14, .04])))
        self.support = self.world.scene.add(FixedCuboid(
            "/World/support", name="support", position=np.array([.06, 0, 0]),
            scale=np.array([.06, .14, .04])))
        self.sample = self.world.scene.add(DynamicCuboid(
            "/World/sample", name="sample", position=np.array([0, 0, .035]),
            scale=np.array([.12, .08, .02]), mass=.008))
        self.view = RigidContactView(
            "/World/sample", filter_paths_expr=["/World/pan", "/World/support"],
            max_contact_count=128)
        self.world.reset()
        self.view.initialize(self.world.physics_sim_view)
        self.physics_steps = 0
        self.measurements = []

    def measure(self):
        for _ in range(480):
            self.world.step(render=False)
        values = []
        for _ in range(240):
            self.world.step(render=False)
            values.append(self.view.get_contact_force_matrix(dt=1/240)[0, :, 2].tolist())
        self.physics_steps += 720
        forces = self.np.mean(self.np.array(values), axis=0)
        result = dict(balance_reading_kg=float(forces[0]/9.81),
                      external_contact_force_N=float(forces[1]),
                      total_support_force_N=float(sum(forces)))
        self.measurements.append(result)
        return result

    def withdraw(self):
        self.support.set_world_pose(position=self.np.array([.06, 0, -.2]))

    def reset(self, offset_m, supported, mass_kg=.008):
        import math
        if not math.isfinite(mass_kg) or mass_kg <= 0:
            raise ValueError("Specimen mass must be finite and positive")
        self.sample.set_mass(mass_kg)
        self.support.set_world_pose(position=self.np.array([.06, 0, 0 if supported else -.2]))
        self.sample.set_world_pose(position=self.np.array([offset_m, 0, .035]),
                                   orientation=self.np.array([1., 0, 0, 0]))
        self.sample.set_linear_velocity(self.np.zeros(3))
        self.sample.set_angular_velocity(self.np.zeros(3))
        return self.measure()


class LiveContactEpisode(ContactReplay):
    def __init__(self, fixture, offset_m, supported, mass_kg=.008):
        self.fixture = fixture
        initial = fixture.reset(offset_m, supported, mass_kg)
        # Only evaluator uses truth. Observation contains the actual measured force.
        super().__init__(dict(mass_truth_kg=mass_kg,
                              shared_reading_kg=initial["balance_reading_kg"],
                              released_reading_kg=initial["balance_reading_kg"]), supported)
        self.initial_physics = initial

    def step(self, action):
        if self.done:
            return {"rejected": "Episode already submitted."}
        if action == "withdraw_support":
            self.fixture.withdraw()
            return super().step(action)
        if action in ("inspect_support", "reweigh"):
            self.actions.append(action)
            measured = self.fixture.measure()
            if action == "inspect_support":
                return {"external_contact_force_N": measured["external_contact_force_N"]}
            self._reading = measured["balance_reading_kg"]
            self._fresh = True
            return {"balance_reading_kg": self._reading}
        return super().step(action)

    def score(self):
        measured = self.fixture.measure()
        result = super().score()
        physical_valid = abs(measured["external_contact_force_N"]) < .001
        result["scientifically_valid"] &= physical_valid
        result["invalid_accepted"] = self.done and not result["scientifically_valid"]
        result["evaluator_physics"] = measured
        return result
