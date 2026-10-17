#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
revision=5870804e4f6aee57bdef68d59f67d328b990d1e1
if [ ! -d "$root/vendor/IsaacLab/.git" ]; then
 git clone https://github.com/isaac-sim/IsaacLab.git "$root/vendor/IsaacLab"
 git -C "$root/vendor/IsaacLab" checkout --detach "$revision"
fi
actual=$(git -C "$root/vendor/IsaacLab" rev-parse HEAD)
if [ "$actual" != "$revision" ]; then
 echo "Expected Isaac Lab $revision; found $actual. Use a clean checkout at the pinned revision." >&2
 exit 1
fi
mkdir -p "$root/.cache/uv" "$root/.tmp"
export UV_CACHE_DIR="$root/.cache/uv"
export TMPDIR="$root/.tmp"
cd "$root/vendor/IsaacLab"
uv sync --frozen --extra isaacsim --extra rsl-rl --extra video
# Licence acceptance was explicitly authorised by the user for this local installation.
# Launch commands use OMNI_KIT_ACCEPT_EULA=yes; do not assume consent for other deployments.
