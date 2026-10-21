"""Bounded final dock approach for the authored +X-facing mobile workstations.

Turn at the staging point before advancing toward a bench. Near a bench, chasing
a tiny lateral position error with a large heading exposes the foot corners.
This is not perception-based docking or a general collision-avoidance controller.
"""
import math


def dock_velocity(dx,dy,yaw):
    distance=math.hypot(dx,dy)
    yaw_error=math.atan2(math.sin(-yaw),math.cos(-yaw))
    if distance<.005:
        finished=abs(yaw_error)<math.radians(1.)
        v=0.;error=yaw_error
    else:
        finished=False
        # Keep the final approach near +X. A large cross-track miss is refused
        # rather than corrected through a diagonal turn close to the bench.
        target_yaw=max(-.04,min(.04,3*dy)) if dx>.005 else 0.
        error=math.atan2(math.sin(target_yaw-yaw),math.cos(target_yaw-yaw))
        v=min(.08,max(.015,dx)) if dx>.002 and abs(yaw)<.05 else 0.
    angular=max(-.3,min(.3,2*error))
    if abs(error)>math.radians(1.) and abs(angular)<.06:angular=math.copysign(.06,angular)
    return v,angular,finished
