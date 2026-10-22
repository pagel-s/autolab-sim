"""Run the actual public-event assertions directly, requiring all six named cases."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import subprocess

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
NODE='/home/sebastian/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node'
command=[NODE,'tests/room-evidence.test.mjs']
result=subprocess.run(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,check=False)
(OUT/'stdout.txt').write_text(result.stdout)
names=['observed no-effect keeps fresh measured mass','legacy withdrawal and new physical motion','an unknown actuator contract','actual decision keeps absent fixture force unknown','actual support comparison is retained separately','a current flag cannot create a mass reading']
checks=[dict(name='process_exited_zero',passed=result.returncode==0),dict(name='all_six_named_assertion_cases_executed',passed=all(name in result.stdout for name in names) and 'tests 6'in result.stdout and 'pass 6'in result.stdout and 'fail 0'in result.stdout)]
paths=['viewer/room-evidence.js','tests/room-evidence.test.mjs',
 'reports/native-room-model-episodes-001/agent-world-0-epoch-0.json','reports/native-room-model-episodes-001/agent-world-3-epoch-0.json']
report=dict(status='passed' if all(c['passed']for c in checks) else 'failed',recorded_utc=datetime.now(timezone.utc).isoformat(),scope=__doc__,command=command,checks=checks,
 assertion_cases=6,source_and_input_sha256={s:hashlib.sha256((ROOT/s).read_bytes()).hexdigest()for s in paths},stdout_sha256=hashlib.sha256((OUT/'stdout.txt').read_bytes()).hexdigest(),
 limits='Public-record interpretation only. No new physics, sensor calibration, agent success or scientific validity is inferred.',
 runner_note='The restricted --test runner previously reported only a file-level case; it was not treated as six assertion passes. This record requires the direct runner to emit every named assertion.')
(OUT/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],report['assertion_cases'],'assertions')
if report['status']!='passed':raise SystemExit(1)
