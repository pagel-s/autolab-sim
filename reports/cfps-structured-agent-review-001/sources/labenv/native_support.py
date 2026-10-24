"""Absolute support-actuator endpoint; integration/physical qualification pending.

The device command is withdrawal to a calibrated park pose. It has no relative
distance parameter. Repeating it at the observed park pose must have no effect
on actuator position or measurement freshness. No scientific validity decision
is made here: even a current mass can be biased.
"""
from copy import deepcopy
import math

CONTRACT='native-support-absolute-1'
TRAVEL_M=.03
POSE_TOLERANCE_M=1e-5


def _pose(value):
    if not isinstance(value,(list,tuple)) or len(value)!=7 or any(type(v)not in(int,float) or not math.isfinite(v) for v in value):
        raise ValueError('Finite native support pose with xyzw quaternion required')
    if abs(sum(v*v for v in value[3:])-1)>1e-4:
        raise ValueError('Unit native support orientation required')
    return list(value)


def plan_withdrawal(episode_initial_pose,observed_pose):
    initial=_pose(episode_initial_pose);observed=_pose(observed_pose)
    same_orientation=min(math.dist(initial[3:],observed[3:]),math.dist(initial[3:],[-v for v in observed[3:]]))<=1e-5
    if math.dist(initial[:2],observed[:2])>POSE_TOLERANCE_M or not same_orientation:
        raise ValueError('Observed support left its calibrated vertical actuator axis')
    target=initial.copy();target[2]-=TRAVEL_M
    if not target[2]-POSE_TOLERANCE_M<=observed[2]<=initial[2]+POSE_TOLERANCE_M:
        raise ValueError('Observed support is outside the calibrated actuator stroke')
    no_effect=abs(observed[2]-target[2])<=POSE_TOLERANCE_M
    return dict(contract=CONTRACT,status='no_effect' if no_effect else 'motion_required',
                episode_initial_pose_m_xyzw=initial,start_pose_m_xyzw=observed,
                target_pose_m_xyzw=target,travel_m=TRAVEL_M,
                reason='support_already_parked' if no_effect else 'absolute_support_withdrawal',
                invalidates_measurements=not no_effect)


def withdrawal_pose(plan,age):
    if plan.get('contract')!=CONTRACT or type(age)not in(int,float) or not math.isfinite(age) or age<0:
        raise ValueError('Declared support motion and nonnegative controller age required')
    if plan['status']=='no_effect':return deepcopy(plan['start_pose_m_xyzw'])
    if plan['status']!='motion_required':raise ValueError('Declared support motion required')
    fraction=min(age/240,1.)
    pose=deepcopy(plan['start_pose_m_xyzw'])
    pose[2]+=fraction*(plan['target_pose_m_xyzw'][2]-pose[2])
    return pose


def parked(plan,observed_pose):
    observed=_pose(observed_pose)
    target=plan['target_pose_m_xyzw']
    return math.dist(observed[:3],target[:3])<=POSE_TOLERANCE_M and min(
        math.dist(observed[3:],target[3:]),math.dist(observed[3:],[-v for v in target[3:]]))<=1e-5
