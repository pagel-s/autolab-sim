"""Wait for a named batch to release the GPU, then run the docking qualification."""
import argparse,json,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--batch-status',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
start=time.monotonic()
while True:
    if time.monotonic()-start>7200:raise TimeoutError('Batch did not finish within two hours; no new GPU job started')
    if a.batch_status.exists():
        state=json.loads(a.batch_status.read_text())
        if state['status'] in ('completed','completed_with_failures'):break
    time.sleep(5)
command=[str(ROOT/'vendor/IsaacLab/.venv/bin/python'),'-u',str(ROOT/'scripts/qualify_mobile_base.py'),'--payload','--dock','--output',str(a.output)]
result=subprocess.run(command,cwd=ROOT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'})
# Keep the physical positive control independent of the LLM comparison.
reference=subprocess.run([str(ROOT/'vendor/IsaacLab/.venv/bin/python'),'-u',str(ROOT/'scripts/run_support_reference.py'),'--output',str(ROOT/'reports/runs/reference-cell-support-001')],cwd=ROOT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'})
arm=subprocess.run([str(ROOT/'vendor/IsaacLab/.venv/bin/python'),'-u',str(ROOT/'scripts/qualify_mobile_base.py'),'--arm','--dock','--output',str(ROOT/'reports/mobile-arm-001')],cwd=ROOT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'})
artifacts=[a.output/'qualification.json',ROOT/'reports/runs/reference-cell-support-001/results.json',ROOT/'reports/mobile-arm-001/qualification.json']
failed=any(not p.exists() or json.loads(p.read_text())['status']=='failed' for p in artifacts)
raise SystemExit(result.returncode or reference.returncode or arm.returncode or int(failed))
