"""Drive a live physical facility through its public HTTP tools, without an LLM."""
import argparse,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from labenv.physical_facility_api import RemoteFacility
from scripts.run_facility import run_reference
p=argparse.ArgumentParser();p.add_argument('--diagnostics',action='store_true');p.add_argument('--url',default='http://127.0.0.1:8791');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
client=RemoteFacility(a.url);deadline=time.monotonic()+300
while True:
    try:client.observe();break
    except OSError:
        if time.monotonic()>deadline:raise
        time.sleep(1)
try:
    result=run_reference(client,diagnostics=a.diagnostics)
finally:
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(client.report(),indent=2)+'\n')
print(json.dumps(dict(success=result['success'],actions=len(result['trace']))))
