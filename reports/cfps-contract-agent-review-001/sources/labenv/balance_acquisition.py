"""Position- and force-window balance acquisition, independent of hidden mass.

Native constraint solvers can retain nonzero instantaneous velocity while a
contact-constrained body's observed pose does not move. Use measured motion at
the acquisition cadence, retain solver velocity separately, and require stable
force plus released custody. A stable reading may still be scientifically biased.
"""
import math


class BalanceAcquisition:
    def __init__(self, sampling_hz=30, samples=15, speed_limit=.001, force_span_fraction=.02):
        self.hz=sampling_hz;self.samples=samples;self.speed_limit=speed_limit
        self.force_span_fraction=force_span_fraction;self.previous=None;self.forces=[]

    def observe(self,position,force,finger_force,solver_speed,enabled=True):
        if len(position)!=3 or not all(math.isfinite(v) for v in (*position,force,finger_force,solver_speed)):
            raise ValueError('Finite balance sensor observations required')
        observed_speed=None if self.previous is None else math.dist(position,self.previous)*self.hz
        self.previous=list(position)
        stable=enabled and finger_force<.001 and observed_speed is not None and observed_speed<=self.speed_limit
        if stable:self.forces.append(abs(force))
        else:self.forces=[]
        self.forces=self.forces[-self.samples:]
        mean=sum(self.forces)/len(self.forces) if self.forces else None
        span=(max(self.forces)-min(self.forces))/max(mean,1e-9) if self.forces else None
        accepted=len(self.forces)==self.samples and mean>0 and span<=self.force_span_fraction
        quality=dict(robot_clear=finger_force<.001,finger_force_N=finger_force,
            sample_position_m=list(position),observed_linear_speed_m_s=observed_speed,
            solver_linear_speed_m_s=solver_speed,sampling_hz=self.hz,
            required_stable_samples=self.samples,stable_samples=len(self.forces),
            force_span_fraction=span,max_force_span_fraction=self.force_span_fraction,
            motion_speed_limit_m_s=self.speed_limit,
            criterion='Released custody, observed position motion and contiguous force-window stability; raw solver velocity retained')
        return (mean/9.81 if accepted else None),quality
