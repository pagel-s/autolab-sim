"""Explicitly approved once-only retained-data V5 invocation; no SDK/model."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
APPROVAL=ROOT/'reports/postterminal-v5-root-source-review-001/actual-assessment-approval.json'
expected='74ffe3c2299232e875df308b969f612e9f119915d8dda310a6ad8941a47d3f89'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if (OUT/'invocation.json').exists():raise SystemExit('Refusing repeated V5 assessment invocation')
assert sha(APPROVAL)==expected
approval=json.loads(APPROVAL.read_text())
assert approval['status']=='authorized_postterminal_V5_assessment_once'
assert approval['automatic_retries_allowed'] is False and approval['missing_receipt_synthesis_allowed'] is False
assert approval['physical_simulator_calls']==approval['model_calls']==0
for field in ('source_sha256','input_sha256'):
    for name,digest in approval[field].items():assert sha(ROOT/name)==digest,name
gate=json.loads((ROOT/'reports/software-qualification-174/qualification.json').read_text())
assert gate['status']=='passed' and gate['production_full_suite_qualified'] is True
for name,digest in gate['source_sha256'].items():assert sha(ROOT/name)==digest,name
assert json.loads((ROOT/'reports/native-contact-short-cycle-cpu-v3-independent-assessment-001/qualification.json').read_text())['status']=='not_qualified'
assert json.loads((ROOT/'reports/native-contact-short-cycle-cpu-v4-independent-assessment-001/qualification.json').read_text())['status']=='not_qualified'
output=ROOT/approval['output']
assert not output.exists() and not (ROOT/'reports/development-owned-qualification-145/admission.json').exists()
runtime=ROOT/'.cache/python-stability-001/install/bin/python3.12'
command=[str(runtime),'-X','faulthandler',str(ROOT/'scripts/assess_native_contact_short_cycle_cpu_v5.py'),
    '--campaign',str(ROOT/'reports/native-contact-short-cycle-cpu-003'),
    '--owner-record',str(ROOT/'reports/development-owned-qualification-145/launch.json'),
    '--host-observations',str(ROOT/'reports/development-owned-qualification-145/host-observations.json'),
    '--output',str(output)]
selected=dict(PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',CUDA_VISIBLE_DEVICES='',
    PYTHONPATH=str(ROOT/'.cache/python-stability-001/bootstrap')+os.pathsep+str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages'))
environment=dict(os.environ);environment.update(selected)
for key in ('PYTHONHOME','PYTHONMALLOC','AUTOLAB_OWNED_COMMAND_PARENT_PID'):environment.pop(key,None)
record=dict(status='invocation_issued_once',started_utc=datetime.now(timezone.utc).isoformat(),
    command=command,cwd=str(ROOT),environment=selected,approval_path=str(APPROVAL.relative_to(ROOT)),
    approval_sha256=expected,approved_source_sha256=approval['source_sha256'],
    approved_input_sha256=approval['input_sha256'],invocation_count=1,
    physical_simulator_calls=0,model_calls=0,missing_receipt_synthesized=False,
    observer_pid=os.getpid(),observer_raw_stat=Path('/proc/self/stat').read_text())
def save():
    (OUT/'invocation.json').write_text(json.dumps(record,indent=2)+'\n')
save()
with (OUT/'stdout-stderr.log').open('xb') as stream:
    process=subprocess.Popen(command,cwd=ROOT,env=environment,stdin=subprocess.DEVNULL,
        stdout=stream,stderr=subprocess.STDOUT)
    record['assessor_pid']=process.pid
    record['assessor_initial_raw_stat']=Path(f'/proc/{process.pid}/stat').read_text()
    save()
    record['exit_code']=process.wait()
record.update(status='exited',finished_utc=datetime.now(timezone.utc).isoformat())
qualification=output/'qualification.json'
if qualification.is_file():record['qualification_sha256']=sha(qualification)
record['missing_receipt_still_absent']=not (ROOT/'reports/development-owned-qualification-145/admission.json').exists()
save()
print(json.dumps({key:record[key] for key in ('status','exit_code','finished_utc','missing_receipt_still_absent')}))
raise SystemExit(record['exit_code'])
