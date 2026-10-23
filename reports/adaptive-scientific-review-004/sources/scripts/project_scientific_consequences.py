"""Create an evaluator-only explanation; does not execute an agent or simulator."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.scientific_consequences import build_report, verify_report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    output = a.output.resolve()
    if not output.is_relative_to(ROOT/'reports'):
        parser.error('Output must be a new reports directory')
    output.mkdir(parents=True, exist_ok=False)
    report = build_report(ROOT)
    verify_report(ROOT, report)
    (output/'projection.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    sources = ['labenv/scientific_consequences.py', 'scripts/project_scientific_consequences.py',
               'viewer/scientific-consequences.js', 'viewer/scientific-consequences.css']
    qualification = dict(status='passed', projection_integrity_passed=True,
                         scientific_success_qualified=False, comparative_rehearsal_benefit_established=False,
                         scope='Deterministic post-hoc arithmetic projection, not a new experiment or new scientific qualification.',
                         source_sha256={p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources},
                         projection_sha256=hashlib.sha256((output/'projection.json').read_bytes()).hexdigest(),
                         original_runs=list(report['runs']), total_worlds=8)
    (output/'qualification.json').write_text(json.dumps(qualification, indent=2)+'\n')
    print(json.dumps(qualification))


if __name__ == '__main__':
    main()
