"""Retain visibility QA of original native images before a fresh paired run.

Old images are development evidence. They do not establish new model success,
physical recovery, contact truth or general camera robustness.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.fixed_visual_evidence_v2 import qualify_image, VIEWS


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    out = a.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = ROOT/'reports/native-placement-visual-001'
    records = []
    for world in [0, 1]:
        for view in [*VIEWS, 'overhead']:
            name = f'agent-world-{world}-revision-1-{view}.png'
            raw = (source/name).read_bytes()
            (out/name).write_bytes(raw)
            records.append(dict(world=world, view=view, source=str((source/name).relative_to(ROOT)), qualification=qualify_image(raw)))
    (out/'fixed_visual_evidence_v2.py').write_bytes((ROOT/'labenv/fixed_visual_evidence_v2.py').read_bytes())
    (out/'source.py').write_bytes(Path(__file__).read_bytes())
    checks = [dict(name='same_predeclared_two_views_pass_both_archived_worlds', passed=all(r['qualification']['status'] == 'passed' for r in records if r['view'] in VIEWS)),
              dict(name='independent_blocked_overhead_control_is_rejected', passed=next(r['qualification']['status'] for r in records if r['world'] == 1 and r['view'] == 'overhead') == 'failed')]
    q = dict(status='passed' if all(c['passed'] for c in checks) else 'failed', fixed_view_policy=list(VIEWS), records=records, checks=checks,
             new_physical_execution_qualified=False, model_perception_qualified=False, useful_recovery_qualified=False,
             input_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file()}, scope=__doc__)
    (out/'qualification.json').write_text(json.dumps(q, indent=2, allow_nan=False)+'\n')
    print(q['status'], len(records), 'original images', flush=True)
    return 0 if q['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
