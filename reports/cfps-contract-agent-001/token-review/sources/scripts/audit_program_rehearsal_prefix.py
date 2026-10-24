"""Freeze and independently review actual requests from a live owned campaign.

This is a point-in-time prefix: waiting for physics never becomes completed
rehearsal, and a selected tool never becomes a scientifically correct diagnosis.
"""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.program_rehearsal_prefix_audit import audit


def observe(job):
    proc=Path('/proc')/str(job['pid']);fields=(proc/'stat').read_text().rsplit(')',1)[1].split()
    argv=[v.decode()for v in(proc/'cmdline').read_bytes().split(b'\0')if v]
    if int(fields[19])!=job['start_ticks']or argv!=job['command']or fields[0]=='Z':raise ValueError('Exact live process generation required for this prefix capture')
    return dict(pid=job['pid'],actual_start_ticks=int(fields[19]),actual_command=argv,state=fields[0])


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--campaign',type=Path,required=True);p.add_argument('--owner',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    parent=a.campaign.resolve();out=a.output.resolve();owner=a.owner.resolve()
    if not parent.is_relative_to(ROOT/'reports')or not owner.is_relative_to(ROOT/'reports'):raise ValueError('Owned local report paths required')
    campaign_raw=(parent/'campaign.json').read_bytes();campaign=json.loads(campaign_raw);agent_raw=(parent/'agent.json').read_bytes()
    launch=json.loads((owner/'launch.json').read_text());child=json.loads((owner/'command/owner.json').read_text())
    model_launch=json.loads((parent/'frozen/model-launch.json').read_text());model_child=json.loads((parent/'frozen/model-child.json').read_text())
    jobs=[launch['jobs'][0],dict(pid=child['owned_pid'],start_ticks=child['owned_start_ticks'],command=child['command']),
        model_launch['jobs'][0],dict(pid=model_child['owned_pid'],start_ticks=model_child['owned_start_ticks'],command=model_child['command'])]
    observed=[observe(job)for job in jobs]
    out.mkdir(parents=True,exist_ok=False)
    (out/'campaign.json').write_bytes(campaign_raw);(out/'agent.json').write_bytes(agent_raw)
    shutil.copytree(parent/'model-wire',out/'model-wire')
    for name in ['launch.json','command/owner.json']:
        target=out/'owner'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((owner/name).read_bytes())
    if agent_raw!=(parent/'agent.json').read_bytes():raise ValueError('Agent prefix advanced during capture; preserve this incomplete snapshot and take a fresh one without restarting the actor')
    snapshot=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),parent_campaign=str(parent.relative_to(ROOT)),
        campaign_identity_verified=True,model_identity_verified=True,owned_processes=observed,
        physical_execution_qualified=False,scientific_success_qualified=False,scope=__doc__)
    (out/'snapshot.json').write_text(json.dumps(snapshot,indent=2)+'\n')
    paths=[Path(__file__),ROOT/'labenv/program_rehearsal_prefix_audit.py']
    for path in paths:
        target=out/'auditor-sources'/path.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(path.read_bytes())
    result=audit(out,ROOT);(out/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:result[k]for k in('status','actual_model_calls','fresh_physical_rehearsal_requests','completed_rehearsals_verified','error')}))
    if not result['execution_integrity_passed']:raise SystemExit(1)


if __name__=='__main__':main()
