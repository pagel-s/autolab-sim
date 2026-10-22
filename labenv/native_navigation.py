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
        target_yaw=max(-.04,min(.04,20*dy)) if dx>.002 else 0.
        error=math.atan2(math.sin(target_yaw-yaw),math.cos(target_yaw-yaw))
        v=min(.08,max(.015,dx)) if dx>.002 and abs(yaw)<.05 else 0.
    angular=max(-.3,min(.3,2*error))
    if abs(error)>math.radians(1.) and abs(angular)<.06:angular=math.copysign(.06,angular)
    return v,angular,finished


class NativeDockController:
    """Bounded odometry-based correction at a qualified staging clearance."""
    def __init__(self,goal,max_corrections=2,staging_clearance_m=.15):
        if type(staging_clearance_m)not in(int,float) or not math.isfinite(staging_clearance_m) or not .15<=staging_clearance_m<=.6:
            raise ValueError('Qualified staging clearance within 0.15..0.6 m required')
        self.goal=tuple(goal);self.staging_x=goal[0]-staging_clearance_m
        self.phase='initialize';self.corrections=0;self.max_corrections=max_corrections

    @staticmethod
    def _angular(error):
        error=math.atan2(math.sin(error),math.cos(error))
        value=max(-.3,min(.3,2*error))
        if abs(error)>math.radians(1.) and abs(value)<.06:value=math.copysign(.06,value)
        return value,error

    def step(self,x,y,yaw):
        dx,dy=self.goal[0]-x,self.goal[1]-y
        if self.phase=='initialize':
            self.phase='retreat' if x>self.staging_x+.03 else 'cross_align'
        if self.phase=='retreat':
            angular,error=self._angular(-yaw)
            if x<=self.staging_x+.002:
                self.phase='cross_align';return 0.,0.,False
            return (-.04 if abs(error)<.03 else 0.),angular,False
        if self.phase=='cross_align':
            if abs(dy)<.001:
                self.phase='face_forward';return 0.,0.,False
            heading=math.copysign(math.pi/2,dy)
            angular,error=self._angular(heading-yaw)
            if abs(error)<.02:self.phase='cross_translate'
            return 0.,angular,False
        if self.phase=='cross_translate':
            if abs(dy)<.001:
                self.phase='face_forward';return 0.,0.,False
            heading=math.copysign(math.pi/2,dy)
            angular,error=self._angular(heading-yaw)
            speed=min(.03,max(.005,abs(dy))) if abs(error)<.05 else 0.
            return speed,angular,False
        if self.phase=='face_forward':
            angular,error=self._angular(-yaw)
            if abs(error)<.02:self.phase='advance'
            return 0.,angular,False
        if self.phase=='advance':
            v,angular,done=dock_velocity(dx,dy,yaw)
            if done:return 0.,0.,True
            if dx<=.003 and math.hypot(dx,dy)>=.005:
                if self.corrections>=self.max_corrections:
                    raise RuntimeError('Native dock exhausted physical correction budget')
                self.corrections+=1;self.phase='retreat'
                return 0.,0.,False
            return v,angular,False
        raise RuntimeError('Unknown native dock phase')
