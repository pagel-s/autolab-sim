"""Independent actual-endpoint/no-effect checks for support actuator evidence.

Production actuator planning is not imported. Legacy journals retain their
relative-motion semantics; presence of an unknown new contract fails closed.
"""
import math


def absolute_contract(events):
    return any(e.get('outcome')=='support_actuator_calibrated' for e in events)


def invalidates_measurements(events,event):
    if absolute_contract(events):return event.get('outcome')=='support_withdrawal_started'
    return event.get('action')=='withdraw'


def audit_support(events):
    markers=[e for e in events if e.get('outcome')=='support_actuator_calibrated']
    if not markers:return dict(contract='legacy_relative',passed=True,checks=[])
    checks=[]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def pose(p):
        return isinstance(p,list) and len(p)==7 and all(type(v)in(int,float) and math.isfinite(v) for v in p) and abs(sum(v*v for v in p[3:])-1)<1e-4
    def near(a,b):
        return pose(a) and pose(b) and math.dist(a[:3],b[:3])<=1e-5 and min(math.dist(a[3:],b[3:]),math.dist(a[3:],[-v for v in b[3:]]))<=1e-5
    check('one_known_episode_calibration',len(markers)==1 and markers[0].get('contract')=='native-support-absolute-1' and pose(markers[0].get('episode_initial_pose_m_xyzw')))
    if not checks[-1]['passed']:return dict(contract='unknown_or_invalid',passed=False,checks=checks)
    initial=markers[0]['episode_initial_pose_m_xyzw'];target=initial.copy();target[2]-=.03
    pending=None;expected_action=None;revision=0
    for event in events:
        kind=event.get('outcome')
        if event.get('action')=='withdraw':
            check('previous_withdrawal_closed_before_next',pending is None and expected_action is None)
            expected_action=event
        elif kind=='loading_recovery_started':revision+=1
        elif kind in ('support_withdrawal_started','support_withdrawal_no_effect'):
            check('requested_withdrawal_and_calibrated_endpoint',expected_action is not None and event.get('contract')=='native-support-absolute-1' and near(event.get('episode_initial_pose_m_xyzw'),initial) and near(event.get('target_pose_m_xyzw'),target))
            observed=event.get('start_pose_m_xyzw')
            if kind=='support_withdrawal_started':
                revision+=1
                start_ok=pose(observed) and observed[2]>target[2]+1e-5 and observed[2]<=initial[2]+1e-5 and math.dist(observed[:2],initial[:2])<=1e-5
                check('actual_motion_invalidates_freshness_once',start_ok and event.get('revision')==revision and event.get('invalidates_measurements')is True)
                pending=event
            else:
                check('no_effect_requires_actual_park_and_same_revision',near(observed,target) and event.get('revision')==revision and event.get('invalidates_measurements')is False)
            expected_action=None
        elif kind=='support_withdrawal_completed':
            check('observed_endpoint_after_physical_settling',pending is not None and near(event.get('observed_pose_m_xyzw'),target) and event.get('revision')==revision and
                  event['step']-pending['step']>=720 and type(event.get('external_support_force_N'))in(int,float) and math.isfinite(event['external_support_force_N']) and event['external_support_force_N']>=0)
            pending=None
        elif kind=='operation_finished' and expected_action is not None:
            check('refused_unexecuted_withdrawal_explicit',event.get('status')=='refused' and event.get('reason')=='support_pose_outside_calibration')
            expected_action=None
        elif kind=='mass':check('measured_mass_revision_follows_actual_effects',event.get('revision')==revision and pending is None)
    aborted=any(e.get('outcome') in ('episode_aborted','episode_truncated') for e in events)
    check('no_unexplained_incomplete_withdrawal',expected_action is None and (pending is None or aborted))
    return dict(contract='native-support-absolute-1',passed=all(c['passed'] for c in checks),checks=checks)
