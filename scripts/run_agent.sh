#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
config="${1:-configs/materials.environment.json}"
fault="${2:-nominal}"
seed="${3:-101}"
case "$fault" in nominal|misaligned_load|identity_uncertain) ;; *) echo 'Unknown fault' >&2; exit 2;; esac
[[ "$seed" =~ ^[0-9]+$ ]] || { echo 'Invalid seed' >&2; exit 2; }
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python -u scripts/run_agent_episode.py --config "$config" --fault "$fault" --seed "$seed" "${@:4}"
report="reports/agent-environment/$(basename "$config" .json)-$fault-$seed/episode.json"
python3 - "$report" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
assert r['status']=='passed', r.get('harness_error',r.get('error',r['status']))
print('Verified agent episode:',r['status'])
PY
