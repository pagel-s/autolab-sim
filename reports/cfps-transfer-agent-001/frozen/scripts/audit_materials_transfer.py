"""Reconstruct a completed reserved material-prior fit without promoting scope."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.materials_transfer_audit import audit


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('fit',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    fit=a.fit.resolve();output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    if not fit.is_relative_to(ROOT/'reports'):raise ValueError('Fit must belong to repository reports')
    hashes={}
    for source in [Path(__file__),ROOT/'labenv/materials_transfer_audit.py']:
        raw=source.read_bytes();(output/source.name).write_bytes(raw);hashes[str(source.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest()
    result=audit(fit);result.update(fit=str(fit.relative_to(ROOT)),review_source_sha256=hashes)
    (output/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print({k:result[k]for k in ('status','execution_integrity_passed','source_predictive_screen_passed','adaptive_coverage_qualified','error')})
    return 0 if result['execution_integrity_passed']else 1


if __name__=='__main__':raise SystemExit(main())
