"""Reproducible protocol/operation/science matrix. No GPU or LLM required."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.protocol_benchmark import LEVELS, make_case, run_case


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--output',default='reports/protocol-benchmark')
    args=p.parse_args()
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    summary=dict(status='running',recorded_at_utc=datetime.now(timezone.utc).isoformat(),
                 evidence_mode='operational_contract',LLM_evaluated=False,cases=[],
                 code_sha256={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest()
                              for f in [ROOT/'labenv/protocol_benchmark.py',ROOT/'labenv/facility.py',ROOT/'scripts/run_facility.py']})
    target=out/'summary.json'
    target.write_text(json.dumps(summary,indent=2)+'\n')
    try:
        for domain in ('materials','biology'):
            for level in LEVELS:
                for split in ('development','evaluation'):
                    case=make_case(domain,level,split)
                    for baseline in ('fixed','adaptive'):
                        report=run_case(case,baseline)
                        filename=case['id']+'-'+baseline+'.json'
                        (out/filename).write_text(json.dumps(report,indent=2)+'\n')
                        summary['cases'].append({k:report[k] for k in ('case_id','baseline','protocol','operation','scientific')})
                        summary['cases'][-1]['report']=filename
                        if baseline=='adaptive' and (not report['protocol']['valid'] or not report['operation']['completed'] or not report['operation']['within_deadline'] or (report['scientific'] is not None and not report['scientific']['valid'])):
                            raise RuntimeError('adaptive reference failed '+case['id'])
        summary['status']='passed'
    except Exception as exc:
        summary.update(status='failed',harness_error=repr(exc))
        raise
    finally:
        target.write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(dict(status=summary['status'],runs=len(summary['cases']),summary=str(target))))

if __name__=='__main__':main()
