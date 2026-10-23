"""Wait for exact higher-priority owners, then run an unchanged MPM attempt."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.owned_command import watch_parent
from labenv.mpm_priority_barrier import execute


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--admission', type=Path, required=True)
    parser.add_argument('--admission-sha256', required=True)
    args = parser.parse_args()
    return execute(ROOT, args.admission, args.admission_sha256)


if __name__ == '__main__':
    raise SystemExit(main())
