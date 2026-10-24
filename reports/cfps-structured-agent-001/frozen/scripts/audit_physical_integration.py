"""Reproducible evidence audit of the bounded physical facility integration.

Checks existing reports; does not rerun physics or certify every stretch goal.
"""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.physical_handoff_audit import audit_handoffs
from labenv.facility import clear_segment
p=argparse.ArgumentParser()
for name,default in [('nominal','physical-scheduler-002'),('detour','physical-scheduler-detour-002'),('parallel','parallel-facilities-001'),('api','physical-api-001')]:
    p.add_argument('--'+name,type=Path,default=ROOT/'reports'/default)
p.add_argument('--output',type=Path,required=True);a=p.parse_args()
checks=[];hashes={}
def check(name,condition):checks.append(dict(check=name,passed=bool(condition)))
def read(path):
    raw=path.read_bytes();hashes[str(path.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
try:
    nominal=read(a.nominal/'qualification.json');detour=read(a.detour/'qualification.json');api=read(a.api/'qualification.json')
    for name,report,directory in [('nominal',nominal,a.nominal),('detour',detour,a.detour),('api',api,a.api)]:
        check(name+'_physical_and_custody',audit_handoffs(report)['status']=='passed')
        check(name+'_source_snapshot',hashlib.sha256((directory/'source.py').read_bytes()).hexdigest()==report['source_sha256'])
    docks=nominal.get('docking_checks',[])
    recovery=any(not before['accepted'] and after['accepted'] and after['refine'] and before['station']==after['station'] and after['physics_step']>before['physics_step'] for before,after in zip(docks,docks[1:]))
    check('failed_dock_physically_recovered',recovery)
    network=detour['station_network'];plan=network['route_planning'][0]
    obstacles=[dict(center=o['center_m'][:2],size=o['size_m'][:2]) for o in network['obstacles']]
    nominal_route=plan['nominal_waypoints_m']
    check('nominal_transit_obstructed',any(not clear_segment(x,y,obstacles,plan['clearance_m']) for x,y in zip(nominal_route,nominal_route[1:])))
    check('planned_route_changed_and_no_contact',plan['planned_waypoints_m']!=nominal_route and detour['peak_obstacle_contact_N']==0)
    parallel=read(a.parallel/'qualification.json')
    check('two_concurrent_complete_labs',parallel['status']=='passed' and len(parallel['worlds'])==2 and parallel['process_overlap_s']>0 and len({w['pid'] for w in parallel['worlds']})==2)
    check('different_layout_inputs',len({w['network_sha256'] for w in parallel['worlds']})==2)
    for w in parallel['worlds']:
        child=read(ROOT/w['output']/'qualification.json')
        check('world_'+str(w['id'])+'_independent_handoff',audit_handoffs(child)['status']=='passed')
        check('world_'+str(w['id'])+'_frozen_runner',child['source_sha256']==parallel['control_source_sha256']['scripts/qualify_mobile_base.py'])
    samples=parallel['memory_samples']
    concurrent=sum(all(k in before.get('frame_updated_s',{}) and k in after.get('frame_updated_s',{}) and after['frame_updated_s'][k]>before['frame_updated_s'][k] for k in ('0','1')) for before,after in zip(samples,samples[1:]))
    check('both_cameras_advanced_in_same_intervals',concurrent>0)
    check('gpu_headroom_retained',min(s['free_mib'] for s in samples)>=1024)
    check('exclusive_gpu_lease',read(a.parallel/'gpu-lease-check.json')['exit_code']==1)
    service=read(a.api/'control-service.json');client=read(a.api/'client-transcript.json')
    check('external_api_completed_without_reset',service['status']=='completed' and service['reset_supported'] is False and client['success'] is True)
    server_actions=[t['action'] for t in api['facility_scheduler']['trace']]
    check('external_commands_match_physical_dispatch',[t['action'] for t in client['trace']]==server_actions)
except (OSError,KeyError,TypeError,ValueError) as exc:
    checks.append(dict(check='complete_well_formed_evidence',passed=False,error=repr(exc)))
result=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',scope=__doc__,checks=checks,input_sha256=hashes,audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2));sys.exit(result['status']!='passed')
