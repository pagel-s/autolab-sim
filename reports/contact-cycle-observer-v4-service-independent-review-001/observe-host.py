"""Read only exact148 live service generations and six old145 generations."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda n:json.loads((ROOT/n).read_text())
launch=read('reports/development-owned-qualification-148/launch.json')
life=read('reports/development-owned-qualification-148/command/owner.json')
expected_env=read('reports/development-owned-qualification-148/actual-environment.json')
physics=read('reports/native-contact-short-cycle-cpu-v5-independent-assessment-001/qualification.json')['ownership']['generations']
job=launch['jobs'][0]
live=[]
for role,pid,ticks,command,parent in (
    ('readonly-service-supervisor',job['pid'],job['start_ticks'],job['command'],None),
    ('readonly-service-child',life['owned_pid'],life['owned_start_ticks'],life['command'],job['pid'])):
    proc=Path('/proc')/str(pid)
    before=(proc/'stat').read_text();argv=[v.decode() for v in (proc/'cmdline').read_bytes().split(b'\0') if v]
    cwd=str((proc/'cwd').resolve());exe=str((proc/'exe').resolve());env={}
    for value in (proc/'environ').read_bytes().split(b'\0'):
        name,sep,value=value.partition(b'=');name=name.decode(errors='replace')
        if name in expected_env:env[name]=value.decode()
    maps=(proc/'maps').read_text()
    (OUT/(role+'-maps.txt')).write_text(maps)
    after=(proc/'stat').read_text();a,b=[v.rsplit(')',1)[1].split() for v in (before,after)]
    assert int(a[19])==int(b[19])==ticks and a[0] not in ('Z','X','x') and b[0] not in ('Z','X','x')
    assert argv==command and cwd==str(ROOT) and int(a[1])==int(b[1]) and (parent is None or int(b[1])==parent)
    assert env==expected_env and sha(Path(exe))=='87835382d3750b86dd9a014e527e0d1720875934b21053447e0fe0602d383d82'
    live.append(dict(role=role,pid=pid,start_ticks=ticks,raw_stat_before=before,raw_stat_after=after,
        argv=argv,cwd=cwd,executable=exe,executable_sha256=sha(Path(exe)),environment=env,
        maps_path=str((OUT/(role+'-maps.txt')).relative_to(ROOT)),maps_sha256=hashlib.sha256(maps.encode()).hexdigest()))
old=[]
for role in physics:
    row=dict(role=role['role'],pid=role['pid'],expected_start_ticks=role['ticks'])
    try:
        raw=(Path('/proc')/str(role['pid'])/'stat').read_text();fields=raw.rsplit(')',1)[1].split()
        row.update(raw_stat=raw,original_generation_active=int(fields[19])==role['ticks'] and fields[0] not in ('Z','X','x'))
    except (FileNotFoundError,ProcessLookupError):row.update(absent=True,original_generation_active=False)
    old.append(row)
assert len(old)==6 and all(not r['original_generation_active'] for r in old)
assert not {(r['pid'],r['start_ticks']) for r in live}&{(r['pid'],r['expected_start_ticks']) for r in old}
result=dict(observed_utc=datetime.now(timezone.utc).isoformat(),observer_pid=os.getpid(),
    observer_raw_stat=Path('/proc/self/stat').read_text(),observer_source_sha256=sha(Path(__file__)),
    live_readonly_service_generations=live,completed_physics_generations=old,
    read_only=True,signals_sent=False,HTTP_requests=0,SDK_calls=0,model_calls=0)
with (OUT/'actual-host.json').open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status='genuine_host_observed',observer_pid=os.getpid(),live_service_generations=2,old_physics_generations_inactive=6)))
