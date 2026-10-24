"""Freeze the explicit mixed Python profile; no model or GPU calls."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.cfps_runtime_binding_v2 import prepare_profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); output = args.output.resolve()
    if not output.is_relative_to(ROOT/'reports') or output.exists(): parser.error('Fresh reports profile file required')
    profile = prepare_profile()
    if Path(sys.executable).resolve() != Path(profile['roles']['actor']['executable']).resolve():
        raise ValueError('Prepare this profile under the explicitly qualified isolated interpreter')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(profile, indent=2)+'\n')
    return 0


if __name__ == '__main__': raise SystemExit(main())
