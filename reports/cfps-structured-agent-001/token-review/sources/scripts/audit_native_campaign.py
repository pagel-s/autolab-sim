"""Audit supplied or model-authored initial plans and optional rehearsal."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.native_campaign_audit import audit_campaign


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    args = parser.parse_args()
    result = audit_campaign(args.run)
    out = args.run / 'campaign-auditor'
    out.mkdir(exist_ok=True)
    sources = [Path(__file__), *(ROOT / 'labenv' / name for name in (
        'native_campaign_audit.py', 'native_control_audit.py', 'native_experiment_audit.py',
        'native_numeric_audit.py', 'native_scientific_plan.py'))]
    result['audit_sources_sha256'] = {}
    for source in sources:
        raw = source.read_bytes()
        (out / source.name).write_bytes(raw)
        result['audit_sources_sha256'][source.name] = hashlib.sha256(raw).hexdigest()
    (args.run / 'campaign-audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result.get(k) for k in ('status', 'operation_integrity_passed',
        'initial_proposal_model_authored', 'rehearsal_requested', 'scientific_valid_worlds',
        'scientific_invalid_worlds', 'error')}))
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    sys.exit(main())
