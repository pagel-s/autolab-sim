#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec ./scripts/run_agent.sh configs/materials.environment.json "${1:-nominal}" "${2:-11}"
