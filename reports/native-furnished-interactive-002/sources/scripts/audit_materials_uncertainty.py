"""Independently reconstruct a completed published-material uncertainty study.

A successful exit means evidence integrity, not successful coverage, an adaptive
confidence guarantee, physical qualification or a discovery.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.materials_uncertainty_audit import audit


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();study=args.study.resolve();output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    if not study.is_relative_to(ROOT/'reports'):raise ValueError('Study must be within repository reports')
    sources={}
    for source in [Path(__file__),ROOT/'labenv/materials_uncertainty_audit.py']:
        raw=source.read_bytes();(output/source.name).write_bytes(raw);sources[str(source.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest()
    result=audit(study)
    result.update(study=str(study.relative_to(ROOT)),review_source_sha256=sources)
    (output/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({key:result[key]for key in ('status','execution_integrity_passed','random_panel_nominal_coverage_met','adaptive_coverage_qualified','physical_validation')},indent=2),flush=True)
    return 0 if result['execution_integrity_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
