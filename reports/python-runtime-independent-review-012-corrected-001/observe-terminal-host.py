"""Read only actual host generations for actual175; never signal processes."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
a=json.loads((ROOT/'reports/python-runtime-full-assessment-012/assessment.json').read_text())
q=json.loads((ROOT/'reports/software-qualification-175/qualification.json').read_text())
life=q['supervision']
expected=[('supervisor',a['pid'],a['supervisor_preterminal']['start_ticks']),
    ('coordinator',life['owned_pid'],life['owned_start_ticks'])]
expected.extend((row['module'],row['owner']['owned_pid'],row['owner']['owned_start_ticks']) for row in q['attempts'])
assert len(expected)==len(q['module_inventory'])+2 and len({(pid,ticks) for _,pid,ticks in expected})==len(expected)
rows=[]
for role,pid,ticks in expected:
    path=Path('/proc')/str(pid)/'stat'
    row=dict(role=role,expected_pid=pid,expected_start_ticks=ticks)
    try:
        raw=path.read_text();fields=raw.rsplit(')',1)[1].split()
        row.update(stat=raw,actual_start_ticks=int(fields[19]),state=fields[0],
            original_generation_active=int(fields[19])==ticks and fields[0] not in ('Z','X','x'))
    except (FileNotFoundError,ProcessLookupError):
        row.update(stat=None,absent=True,original_generation_active=False)
    rows.append(row)
observer=dict(pid=os.getpid(),stat=Path('/proc/self/stat').read_text(),executable=os.readlink('/proc/self/exe'))
assert observer['pid']>1 and observer['stat'].startswith(str(observer['pid'])+' ')
now=datetime.now(timezone.utc)
host=dict(observed_utc=now.isoformat(),observer=observer,generations=rows,read_only=True,
    signals_sent=False,SDK_or_model_calls=0)
host_path=OUT/'postterminal-host.json'
with host_path.open('x') as stream:stream.write(json.dumps(host,indent=2)+'\n')
checks=[dict(name='all_original_generations_inactive',passed=all(not row['original_generation_active'] for row in rows)),
    dict(name='actual_host_observation_after_actual_full_assessment_finished',passed=now.timestamp()>=a['finished_unix'])]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=dict(status='passed' if all(row['passed'] for row in checks) else 'failed',checks=checks,check_count=2,
    generation_count=len(expected),input_sha256={str(path.relative_to(ROOT)):sha(path) for path in
        (OUT/'review.json',host_path,Path(__file__),ROOT/'reports/software-qualification-175/qualification.json')},
    qualification_mode='fresh_process_per_test_module_v1',long_lived_runtime_stability_established=False,
    scientific_qualification=False,physical_qualification=False)
with (OUT/'postterminal-review.json').open('x') as stream:stream.write(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(dict(status=receipt['status'],observer_pid=observer['pid'],generation_count=len(expected),
    all_original_generations_inactive=checks[0]['passed'])))
