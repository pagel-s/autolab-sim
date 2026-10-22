"""Independently assess saved MPM evidence; never runs or changes simulation."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.mpm_compression_audit import audit


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.resolve().is_relative_to(args.run.resolve()):
        parser.error('Keep the new assessment outside the immutable execution folder')
    args.output.mkdir(parents=True,exist_ok=False)
    result=audit(args.run)
    (args.output/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    for source in (Path(__file__),ROOT/'labenv/mpm_compression_audit.py'):
        (args.output/source.name).write_bytes(source.read_bytes())
    print(dict(status=result['status'],checks=len(result['checks']),passed=sum(c['passed'] for c in result['checks'])))
    return 0 if result['numerically_qualified'] else 1


if __name__=='__main__':raise SystemExit(main())
