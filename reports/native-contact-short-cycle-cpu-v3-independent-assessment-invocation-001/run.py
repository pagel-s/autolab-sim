"""Once-only invocation of the predeclared retained-data V3 assessor."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PLAN = ROOT / 'reports/native-contact-short-cycle-cpu-v3-independent-assessment-plan-001/plan.json'
receipt = OUT / 'invocation.json'
if receipt.exists():
    raise SystemExit('Refusing a repeated independent assessor invocation')
plan = json.loads(PLAN.read_text())
for name, digest in plan['held_assessor_source_sha256'].items():
    if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
        raise SystemExit('Held assessor source differs: ' + name)
constructor = ROOT / 'reports/native-contact-construction-independent-001/qualification.json'
if hashlib.sha256(constructor.read_bytes()).hexdigest() != plan['required_constructor_review_sha256']:
    raise SystemExit('The predeclared construction review differs')
command = plan['command']
if Path(command[-1]).exists():
    raise SystemExit('Refusing an existing canonical assessment output')
environment = dict(os.environ)
environment.update(plan['environment'])
record = dict(started_utc=datetime.now(timezone.utc).isoformat(), command=command,
    cwd=str(ROOT), environment=plan['environment'], invocation_count=1,
    plan_sha256=hashlib.sha256(PLAN.read_bytes()).hexdigest(),
    held_assessor_source_sha256=plan['held_assessor_source_sha256'],
    SDK_or_model_calls_by_launcher=0, process_signals_sent=False)
receipt.write_text(json.dumps(record, indent=2) + '\n')
with (OUT / 'stdout-stderr.log').open('xb') as stream:
    child = subprocess.Popen(command, cwd=ROOT, env=environment,
        stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT)
    record['assessor_pid'] = child.pid
    receipt.write_text(json.dumps(record, indent=2) + '\n')
    record['exit_code'] = child.wait()
record['finished_utc'] = datetime.now(timezone.utc).isoformat()
result = Path(command[-1]) / 'qualification.json'
if result.is_file():
    record['qualification_sha256'] = hashlib.sha256(result.read_bytes()).hexdigest()
receipt.write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps({key: record[key] for key in ('exit_code', 'finished_utc')}))
raise SystemExit(record['exit_code'])
