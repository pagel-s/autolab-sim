#!/usr/bin/env bash
# Start one pinned model server per GPU for parallel batches; prints the matching --worker flags.
# Usage: scripts/serve_agent_pool.sh RUN_ID GPU [GPU ...]   e.g. scripts/serve_agent_pool.sh pool-001 0 1 2 3 4 5
# Stop: kill the PIDs in reports/agent-pool/RUN_ID/pids
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
run_id=$1; shift
revision=40c069824f4251a91eefaf281ebe4c544efd3e18
model=qwen3-14b-nf4-thinking
pool="$root/reports/agent-pool/$run_id"
mkdir -p "$pool"
: > "$pool/pids"
for gpu in "$@"; do
  port=$((8790 + gpu))
  CUDA_VISIBLE_DEVICES=$gpu "$root/.venv-cosmos3/bin/python" -u "$root/scripts/serve_local_quantized_agent.py" \
    --thinking --thought-token-cap 256 --model-id "$model" --revision "$revision" \
    --model-path "$root/.cache/models/models--Qwen--Qwen3-14B/snapshots/$revision" \
    --port "$port" --output "$pool/gpu-$gpu" > "$pool/gpu-$gpu.log" 2>&1 &
  echo $! >> "$pool/pids"
done
for gpu in "$@"; do
  port=$((8790 + gpu))
  for _ in $(seq 180); do
    if curl -sf "http://127.0.0.1:$port/health" | grep -q '"status": "ready"'; then break; fi
    sleep 2
  done
  curl -sf "http://127.0.0.1:$port/health" | grep -q '"status": "ready"' || { echo "GPU $gpu server not ready; see $pool/gpu-$gpu.log" >&2; exit 1; }
done
printf -- '--worker %s ' $(for gpu in "$@"; do echo "$gpu=http://127.0.0.1:$((8790 + gpu))/v1"; done)
echo
