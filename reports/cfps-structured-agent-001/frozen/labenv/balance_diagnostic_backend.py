"""Fixed-arm cell with a separate instrumented, retractable positioning support.

An explicitly authored fault distribution, not a claim about a commercial balance.
The external support shares specimen load physically; the balance reports only
its own load. Public diagnostics report sensor observations, not a validity label.
"""
from .isaac_backend import IsaacBackend

class BalanceDiagnosticBackend(IsaacBackend):
    def __init__(self,*,shared_support=True,**kwargs):
        self.shared_support=shared_support
        super().__init__(**kwargs)

    def configure_scene(self,stage):
        import numpy as np
        from pxr import UsdPhysics
        from isaacsim.core.api.objects import DynamicCuboid
        self.support_origin=self.frame('balance')+np.array([.012,0.,-.006])
        position=self.support_origin.copy()
        if not self.shared_support:position[2]-=.2
        self.diagnostic_support=self.world.scene.add(DynamicCuboid('/World/PositioningSupport',name='positioning_support',position=position,scale=np.array([.012,.05,.012]),mass=.1,color=np.array([.4,.4,.4])))
        UsdPhysics.RigidBodyAPI(self.diagnostic_support.prim).CreateKinematicEnabledAttr(True)
        self.extra_contact_filters=['/World/PositioningSupport']

    def inspect_support(self,sid):
        import numpy as np
        self.select_sample(sid)
        forces=[]
        for _ in range(120):
            self.tick()
            forces.append(self.contacts.get_contact_force_matrix(dt=1/240)[0,self.extra_contact_start,:].copy())
        force=np.mean(forces,axis=0)
        return dict(external_contact_force_N=float(np.linalg.norm(force)),sensor='instrumented_positioning_support',measurement_requires_new_reading=True)

    def withdraw_support(self):
        import numpy as np
        start=self.diagnostic_support.get_world_pose()[0]
        end=self.support_origin+np.array([0.,0.,-.2])
        for i in range(240):
            self.diagnostic_support.set_world_pose(position=start+(end-start)*(i+1)/240)
            self.tick()
        return dict(command_completed=True,mass_requires_new_reading=True,actuator='kinematic positioning support')

    def reweigh(self,sid):
        self.placement(sid,'balance','balance')
        return dict(mass_kg=(self.last_force['balance']-self.tare['balance'])/9.81,
                    provenance='simulated_sensor',sensor='balance support force',measurement_current=True)
