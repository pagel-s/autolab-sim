"""Plate transport with driven, contact-based loading drawers.

Automation-adapted handling geometry, not a manufacturer's digital twin.
"""
from .isaac_backend import IsaacBackend

class BiologyBackend(IsaacBackend):
    def reset(self, *args, **kwargs):
        self.slides = {}
        super().reset(*args, **kwargs)
        from isaacsim.core.prims import SingleRigidPrim
        self.slides = {s: SingleRigidPrim('/World/'+s+'/'+body, name=s+'_slide')
                       for s, body in [('reader','Drawer'),('incubator','Shuttle')]}
        for body in self.slides.values(): body.initialize()
        self.slide_events = []
        self.settle(240)

    def frame(self, station):
        import numpy as np
        if station in self.slides:
            return self.slides[station].get_world_pose()[0] + np.array([0,0,.006])
        return super().frame(station)

    def slide(self, station, target):
        from pxr import UsdPhysics
        if station not in self.slides: return
        instance = next(i for i in self.config['layout']['instances'] if i['id']==station)
        origin_y = instance['position'][1] - .12
        actual = self.slides[station].get_world_pose()[0][1] - origin_y
        if abs(actual-target)<.001: return
        joint = self.config['devices'][station]['joint']
        drive = UsdPhysics.DriveAPI(self.world.stage.GetPrimAtPath('/World/'+station+'/'+joint), 'linear')
        for i in range(720):
            u=(i+1)/720;u=u*u*(3-2*u)
            drive.GetTargetPositionAttr().Set(float(actual+(target-actual)*u))
            self.tick()
        self.settle(240)
        measured = float(self.slides[station].get_world_pose()[0][1]-origin_y)
        self.slide_events.append(dict(station=station,target_m=target,measured_m=measured))
        self.record('drawer_motion',station=station,target_m=target,measured_m=measured)
        if abs(measured-target)>.002: raise RuntimeError('drawer motion obstructed')

    def pick(self, sid, station):
        self.slide(station,-.26)
        super().pick(sid,station)

    def readiness(self, sid, device, completed):
        before=self.placement(sid,device,device)
        if not before.robot_clear or not before.settled or before.position_error_m>.002:
            return {}
        self.slide(device,0.)
        evidence=self.placement(sid,device,device)
        stable=evidence.settled and evidence.position_error_m<=.002 and evidence.robot_clear
        return dict(shuttle_closed=stable, drawer_closed=stable, identity_verified=True,
                    lid_absent=True, incubated=any(s.get('capability')=='incubate' and s['id'] in completed for s in self.config['workflow']['steps']))

    def report(self):
        r=super().report();r['drawer_movements']=self.slide_events
        r['limitations'] += ['lid absence fixed by lidless asset; no removable lid model',
            'identity gate enforced by orchestration, not optical perception',
            'automation-adapted lowered drawer fascia and raised carrier grasp pad',
            'programmed incubation exposure only; no thermal dynamics']
        return r
