"""Capture changing actual-model prefixes, then independently audit terminal science.

Read-only CPU observer. No model call, physical run, retry or policy is inserted.
Failed captures are retained. Only independently passing complete prefixes are
published to the human observer; a terminal assessment still requires actual exit.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import select
import shutil
import sys
import time

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import run_owned,watch_parent
from labenv.program_rehearsal_prefix_audit import audit as audit_prefix
from labenv.program_campaign_audit import audit as audit_campaign


def ready(agent):
    rows=agent.get('decisions',[])
    return bool(rows)and all(row.get('selected')and len(row.get('calls',[]))>=2 and all(c.get('status')=='completed'for c in row['calls'])for row in rows)


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--campaign',type=Path,required=True);p.add_argument('--owner',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    folder=a.campaign.resolve();owner=a.owner.resolve();out=a.output.resolve()
    if any(not path.is_relative_to(ROOT/'reports')for path in(folder,owner,out)):p.error('Owned report paths required')
    out.mkdir(parents=True,exist_ok=False);report=dict(status='starting',scope=__doc__,attempts=[],published=[],physical_execution_started=False,inference_started=False)
    def save():
        tmp=out/'watch.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'watch.json')
    sources={}
    for path in [Path(__file__),ROOT/'scripts/audit_program_rehearsal_prefix.py',*(ROOT/'labenv'/n for n in('program_campaign_audit.py','program_rehearsal_prefix_audit.py','scientific_program_physical_audit.py','owned_command.py'))]:
        name=str(path.relative_to(ROOT));target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);raw=path.read_bytes();target.write_bytes(raw);sources[name]=hashlib.sha256(raw).hexdigest()
    report['source_sha256']=sources;save();descriptor=None
    try:
        launch=json.loads((owner/'launch.json').read_text());job=launch['jobs'][0];proc=Path('/proc')/str(job['pid'])
        fields=(proc/'stat').read_text().rsplit(')',1)[1].split();argv=[v.decode()for v in(proc/'cmdline').read_bytes().split(b'\0')if v]
        if int(fields[19])!=job['start_ticks']or argv!=job['command']or fields[0]=='Z':raise ValueError('Exact live campaign supervisor required when starting its evidence watcher')
        descriptor=os.pidfd_open(job['pid']);poll=select.poll();poll.register(descriptor,select.POLLIN)
        after=(proc/'stat').read_text().rsplit(')',1)[1].split()
        if int(after[19])!=job['start_ticks']:raise ValueError('Campaign generation changed before pidfd binding')
        report.update(status='observing',started_utc=datetime.now(timezone.utc).isoformat(),campaign=str(folder.relative_to(ROOT)),owner=str(owner.relative_to(ROOT)),supervisor_start_ticks=job['start_ticks']);save();seen=set()
        while not poll.poll(0):
            if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha for name,sha in sources.items()):raise ValueError('Evidence watcher source changed')
            raw=(folder/'agent.json').read_bytes();agent=json.loads(raw);campaign=json.loads((folder/'campaign.json').read_text())
            key=hashlib.sha256(raw+json.dumps(campaign['phases'],sort_keys=True).encode()).hexdigest()
            if key not in seen and ready(agent):
                seen.add(key);index=len(report['attempts']);target=out/'captures'/f'prefix-{index:03d}';receipt=out/'capture-owners'/f'prefix-{index:03d}'
                row=dict(index=index,status='capturing',agent_sha256=hashlib.sha256(raw).hexdigest(),output=str(target.relative_to(ROOT)));report['attempts'].append(row);save()
                command=[sys.executable,'-X','faulthandler',str(ROOT/'scripts/audit_program_rehearsal_prefix.py'),'--campaign',str(folder),'--owner',str(owner),'--output',str(target)]
                result=run_owned(command,receipt,cwd=ROOT);path=target/'qualification.json'
                assessment=json.loads(path.read_text())if path.exists()else{}
                row.update(status='verified'if result['returncode']==0 and assessment.get('execution_integrity_passed')is True else'capture_not_verified',owner=str((receipt/'owner.json').relative_to(ROOT)),assessment_status=assessment.get('status'))
                if row['status']=='verified':
                    published=ROOT/'reports'/f'program-rehearsal-prefix-{out.name}-{index:03d}'
                    shutil.copytree(target,published,ignore=shutil.ignore_patterns('qualification.json'))
                    reviewed=audit_prefix(published,ROOT)
                    if not reviewed['execution_integrity_passed']:raise ValueError('Published prefix did not reconstruct after its exact copy')
                    tmp=published/'qualification.tmp';tmp.write_text(json.dumps(reviewed,indent=2)+'\n');tmp.replace(published/'qualification.json')
                    report['published'].append(dict(folder=str(published.relative_to(ROOT)),finalization_requested=reviewed['finalization_requested'],completed_rehearsals=reviewed['completed_rehearsals_verified'],model_calls=reviewed['actual_model_calls']))
                save()
            poll.poll(1000)
        report['status']='reviewing_terminal_evidence';save()
        final=[r for r in report['published']if r['finalization_requested']]
        if not final:raise ValueError('No independently captured finalized model prefix; completed science cannot be inferred')
        result=audit_campaign(folder,ROOT,ROOT/final[-1]['folder'],owner)
        (out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');report.update(status=result['status'],execution_integrity_passed=result['execution_integrity_passed'])
    except BaseException as exc:
        report.update(status='not_qualified',error=repr(exc))
        if not(out/'qualification.json').exists():
            (out/'qualification.json').write_text(json.dumps(dict(status='not_qualified',execution_integrity_passed=False,fresh_rehearsals_qualified=False,
                final_transfer_qualified=False,scientific_success_qualified=False,comparative_rehearsal_benefit_established=False,error=repr(exc),scope=__doc__),indent=2)+'\n')
        raise
    finally:
        if descriptor is not None:os.close(descriptor)
        report['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    return 0 if report['execution_integrity_passed']else 1


if __name__=='__main__':raise SystemExit(main())
