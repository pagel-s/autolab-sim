"""Wait for an exact campaign owner, then independently assess native evidence."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.native_program_campaign_audit import audit

def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--campaign',type=Path,required=True);p.add_argument('--owner',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    names=['scripts/audit_native_quantized_program_campaign.py','labenv/native_program_campaign_audit.py','labenv/quantized_cpu_inference.py','labenv/program_rehearsal_agent.py','labenv/program_campaign_audit.py','labenv/scientific_program_physical_audit.py']
    hashes={}
    for name in names:
        path=ROOT/name;target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);raw=path.read_bytes();target.write_bytes(raw);hashes[name]=hashlib.sha256(raw).hexdigest()
    wait_for_owner(a.owner/'launch.json')
    if any(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=sha for n,sha in hashes.items()):raise ValueError('Campaign auditor sources changed while waiting')
    result=audit(a.campaign,ROOT,a.owner);(out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(result['checks']),result.get('error'));return 0 if result['execution_integrity_passed']else 1

if __name__=='__main__':raise SystemExit(main())
