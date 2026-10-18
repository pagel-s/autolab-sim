#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
domain="${1:-biology}"
fault="${2:-nominal}"
seed="${3:-211}"
policy="${4:-q}"
case "$domain" in biology|materials) ;; *) exit 2;; esac
case "$fault" in nominal|misaligned_load|identity_uncertain) ;; *) exit 2;; esac
case "$policy" in q|llm) ;; *) exit 2;; esac
[[ "$seed" =~ ^[0-9]+$ ]] || exit 2
# Refuse to contact an unrelated service already using the evaluation port.
python3 - <<'PORT'
import socket
with socket.socket() as listener:
    listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    listener.bind(('127.0.0.1',8783))
PORT
mkdir -p reports/model-evaluation
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python -u scripts/serve_agent.py --config "configs/$domain.environment.json" --seed "$seed" --fault "$fault" --port 8783 > "reports/$domain-$fault-service.log" 2>&1 &
service_pid=$!
trap 'kill "$service_pid" 2>/dev/null || true; wait "$service_pid" 2>/dev/null || true' EXIT
python3 - "$service_pid" <<'PY'
import os,sys,time,urllib.request
for _ in range(90):
    os.kill(int(sys.argv[1]),0)
    try:
        with urllib.request.urlopen('http://127.0.0.1:8783/health',timeout=1) as r:
            if r.status==200:break
    except OSError:time.sleep(1)
else:raise RuntimeError('Isaac API startup timeout')
PY
vendor/IsaacLab/.venv/bin/python -u scripts/evaluate_agent.py --url http://127.0.0.1:8783 --policy "$policy" --output "reports/model-evaluation/$policy-$domain-$fault-$seed.json"
