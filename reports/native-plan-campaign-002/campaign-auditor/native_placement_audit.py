"""Independent checks for physically offset loading and requested regrasp.

Checks measured starting/ending poses, actual grasp/lift/deposit events and
operation lineage. Input-file/source provenance is checked by the session audit.
"""
import json
import math
from pathlib import Path


def audit_placement(physical,episode,physical_folder):
    checks=[]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    prefix=f'world_{episode["id"]}_epoch_{episode["epoch"]}_'
    if physical_folder is None:
        check(prefix+'placement_inputs_available',False);return checks
    network=json.loads((Path(physical_folder)/'station-network.json').read_text())
    nominal=next(s['sample_position_m'] for s in network['stations'] if s['id']=='measurement')
    events=episode['events']
    if physical.get('placement_cases') is not None:
        case=physical['placement_cases']['cases'][episode['id']]
        if physical['requested_stage']=='balance':
            initial=physical['initial_sample_positions_m'][episode['id']]
        else:
            deposits=[e for e in events if e.get('station')=='measurement' and e.get('outcome') in ('verified_deposit','measurement_loading_pose_unverified')]
            initial=deposits[0].get('sample_position_m') if deposits else None
        expected=[nominal[0]+case['placement_offset_x_m'],nominal[1],nominal[2]]
        check(prefix+'placement_physically_applied',isinstance(initial,list) and len(initial)==3
            and math.dist(initial[:2],expected[:2])<.005 and abs(initial[2]-expected[2])<.008)
    starts=[(k,e) for k,e in enumerate(events) if e.get('outcome')=='loading_recovery_started']
    ends=[(k,e) for k,e in enumerate(events) if e.get('outcome')=='loading_recovery_completed']
    requested=[e for e in events if e.get('action')=='recenter']
    refused=[e for e in events if e.get('outcome')=='operation_finished' and e.get('reason') in ('outside_regrasp_capture_volume','regrasp_requires_measurement_dock')]
    check(prefix+'no_implicit_regrasp',len(requested)==len(starts)+len(refused) and len(starts)==len(ends))
    for number,((a,start),(b,end)) in enumerate(zip(starts,ends)):
        span=events[a+1:b]
        grasps=[e for e in span if e.get('outcome')=='bilateral_grasp']
        lifts=[e for e in span if e.get('outcome')=='lift_verified']
        deposits=[e for e in span if e.get('outcome')=='verified_deposit' and e.get('station')=='measurement']
        finish=[e for e in events[b+1:] if e.get('outcome')=='operation_finished' and e.get('attempt_id')==start.get('attempt_id')]
        final=end.get('sample_position_m',[])
        check(prefix+f'regrasp_{number}_actual_contact_and_fresh_boundary',a<b and
            len(grasps)==len(lifts)==len(deposits)==len(finish)==1 and
            min(grasps[0].get('finger_forces_N',[0]))>.01 and lifts[0].get('measured_lift_m',0)>.07 and
            deposits[0].get('error_m',1)<=.01 and len(final)==3 and math.dist(final,nominal)<=.01 and
            start.get('revision')==end.get('revision') and finish[0].get('status')=='completed' and
            end['step']>start['step'] and not any(e.get('action') in ('weigh','assay','accept') for e in span))
    for refusal in (e for e in events if e.get('outcome')=='assay_loading_refused'):
        check(prefix+'actual_loading_refusal_at_'+str(refusal['step']),
            refusal.get('position_error_m',0)>.01 or refusal.get('finger_contact_N',0)>.001
            or refusal.get('pan_contact_N',1)<.005 or refusal.get('total_support_contact_N',1)<physical.get('minimum_loaded_contact_N',.04))
    return checks
