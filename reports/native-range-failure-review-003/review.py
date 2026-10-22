"""Review retained attempt 008 without promoting partial jobs to full success."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from labenv.native_control_audit import source_snapshots_intact
from labenv.room_plan_audit import audit_job

run=ROOT/'reports/native-room-spatial-range-008';base=run/'session/physical';inputs={};checks=[]
def bind(path):
    path=Path(path).resolve()
    if not path.is_relative_to(run):raise ValueError('Review evidence escaped original run')
    inputs[str(path.relative_to(run))]=hashlib.sha256(path.read_bytes()).hexdigest();return inputs[str(path.relative_to(run))]
def read(path):bind(path);return json.loads(Path(path).read_text())
physical=read(base/'qualification.json');owner=read(run/'session/session.json');stop=read(run/'development-stop.json');network=read(base/'station-network.json')
for name in physical['source_sha256']:bind(base/name)
observations=[];domains=[]
for world in physical['worlds']:
    i=world['id'];events=world['events']
    for assay in [e for e in events if e.get('outcome')=='assay']:
        job=next(e for e in events if e.get('outcome')=='assay_submitted' and e['job_id']==assay['job_id'])
        domains.append(audit_job(physical,world,job,assay,network,base,read,bind,
            lambda name,value:checks.append(dict(name=f'world-{i}-{name}',passed=bool(value))),cameras_required=True))
    replans=[e for e in events if e.get('outcome')=='range_replanned']
    observations.append(dict(world=i,last_replan={k:replans[-1][k] for k in ('step','scan_id','start_m','goal_m','aligned_final_segment')},
        completed_assays=sum(e.get('outcome')=='assay' for e in events),archived=any(e.get('station')=='archive' and e.get('outcome')=='verified_deposit' for e in events)))
result=dict(status='reviewed_partial_execution',scope=__doc__,full_workflow_qualified=False,scientific_completion_claimed=False,
    original_status=physical['status'],physical_steps=physical['steps'],stop=stop,owned_worker_stopped=owner['shutdown']['stopped'],
    executed_source_snapshots_intact=source_snapshots_intact(base,physical['source_sha256']),
    process_jobs_integrity_passed=len(domains)==2 and all(domains) and all(c['passed'] for c in checks),
    checks=checks,observations=observations,input_sha256=inputs,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    conclusion='Developer stopped the identity-verified run before its navigation timeout after diagnosing a kinematically unreachable forward-only waypoint. Two loaded guarded numerical compression jobs were independently checked here; archive handoffs and full workflow success remain unqualified.',
    repair='Fresh planner must require forward +X reachability and existing heading/lateral limits before admitting an already-aligned shortcut. Otherwise obtain a rotation-clear transit/approach anchor. Cart and collision guard unchanged.')
Path(__file__).with_name('review.json').write_text(json.dumps(result,indent=2)+'\n')
print('PARTIAL REVIEW',len(checks),'process checks',result['process_jobs_integrity_passed'],'full workflow',False)
