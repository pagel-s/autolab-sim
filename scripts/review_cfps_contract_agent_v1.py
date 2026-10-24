"""Independently replay a retained explicit-contract CFPS campaign; no model calls."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.cfps_contract_audit_v1 import audit_campaign


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaign', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() or not output.is_relative_to(ROOT/'reports'):
        parser.error('Fresh report output file required')
    result = audit_campaign(args.campaign)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(result['status'], 'execution integrity; recommendation:', result['recorded_source_recommendation_completed'])
    return 0 if result['execution_integrity_passed'] else 1


if __name__ == '__main__': raise SystemExit(main())
