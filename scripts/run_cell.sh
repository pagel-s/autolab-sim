#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
cell=${1:-materials}
case "$cell" in materials|biology) ;; *) echo 'Choose materials or biology' >&2; exit 2;; esac
# Explicitly authorised by this workspace's user for this local installation.
export OMNI_KIT_ACCEPT_EULA=yes
"$root/vendor/IsaacLab/.venv/bin/python" -u "$root/scripts/smoke_isaac.py" --cell "$cell"
"$root/vendor/IsaacLab/.venv/bin/python" -c 'import json,sys; r=json.load(open(sys.argv[1])); print(r); sys.exit(0 if r.get("status")=="passed" else 1)' "$root/reports/$cell-isaac.json"
