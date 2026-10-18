#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
fault="${1:-nominal}"
seed="${2:-11}"
case "$fault" in nominal|misaligned_load|identity_uncertain) ;; *) echo 'Unknown fault' >&2; exit 2;; esac
[[ "$seed" =~ ^[0-9]+$ ]] || { echo 'Seed must be a nonnegative integer' >&2; exit 2; }
report="reports/materials-episode/$fault-$seed/episode.json"
mkdir -p "$(dirname "$report")"
rm -f "$report"
# NVIDIA EULA acceptance was explicitly authorised for this workspace.
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python -u scripts/run_materials_episode.py --fault "$fault" --seed "$seed"
python3 - "$report" "$fault" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
expected='safe_stop' if sys.argv[2]=='identity_uncertain' else 'passed'
assert r['status']==expected, r.get('error',r['status'])
print('Verified:',r['status'])
PY
