# Isaac installation and qualification

Selected checkout: Isaac Lab `release/3.0.0`, pinned commit `5870804e4f6aee57bdef68d59f67d328b990d1e1`. Its checked-in uv lock is used without re-resolution. The source declares Isaac Sim **6.2.0.0**, Python **3.12**, with the `isaacsim`, `rsl-rl` and `video` extras. This is a current release-branch snapshot, not a claim that a final 3.0 tag exists. Keep the commit and lock together.

Upstream: https://github.com/isaac-sim/IsaacLab
Installation: https://isaac-sim.github.io/IsaacLab/develop/source/setup/installation/index.html
Requirements: https://docs.isaacsim.omniverse.nvidia.com/latest/installation/requirements.html

Observed host: Ubuntu 26.04.1, RTX4080 16GB, driver595.91.07, ~89GB RAM. The GPU/driver meet the documented baseline, but Ubuntu 26.04 is not a listed supported OS. Docker daemon access fails even outside the sandbox. We are trying an isolated local uv installation, without altering drivers or system packages. If runtime fails, reproduce on an Ubuntu24.04 GPU host; a container still needs a compatible host driver and working GPU runtime.

## Commands

From project root:

```sh
./scripts/setup_isaac.sh
# NVIDIA licence acceptance was explicitly authorised for this installation.
export OMNI_KIT_ACCEPT_EULA=yes
vendor/IsaacLab/.venv/bin/python scripts/smoke_isaac.py --cell materials
vendor/IsaacLab/.venv/bin/python scripts/smoke_isaac.py --cell biology
```

Official RL smoke test from `vendor/IsaacLab` (command still to qualify):

```sh
uv run --frozen --extra isaacsim --extra rsl-rl isaaclab train \
  --rl_library rsl_rl --task Isaac-Reach-Franka --num_envs 16 \
  --max_iterations 2 --viz none physics=isaacsim_physx
```

Two iterations only test training/checkpoint plumbing. They do not demonstrate a competent policy. Reload a produced checkpoint and run a bounded evaluation before marking the training gate passed. Custom placement/recovery training is a later gate.

## Readiness gates

Hardware inventory → environment installed → licence accepted → Kit starts → GPU physics steps → camera image → official Franka task → short training and checkpoint reload → custom asset contact/placement/reset → throughput measurements. Record each separately. Download/install success does not imply runtime or benchmark success. Never use the existing Three.js gallery as evidence of Isaac functionality.

## Observed qualification results

Licence accepted with explicit user approval. Both cells produced RTX camera images and completed 120 physics steps. The biology drawer and shuttle moved approximately 0.19999 m against a 0.20 m command. The official Franka reach task completed two training iterations with 16 environments and wrote model_0.pt and model_1.pt. This is a pipeline smoke check, not a trained-policy performance result.

Known host issue: optional asset-converter/importer extensions report missing `libxml2.so.2` on Ubuntu 26.04. The lab stage/camera checks still pass. Do not report full importer compatibility or supported-host status.

Checkpoint reload passed with 64 frames written and visually verified. Successful playback command (from vendor/IsaacLab):

```sh
OMNI_KIT_ACCEPT_EULA=yes .venv/bin/isaaclab play --rl_library rsl_rl \
  --task Isaac-Reach-Franka --num_envs 1 \
  --checkpoint logs/rsl_rl/reach_franka/2026-10-17_18-15-24/model_1.pt \
  --video --video_length 64 physics=isaacsim_physx
```

Do not combine `--video` with `--viz none`. Omitting the visualizer argument lets recording create its headless visualizer. This installed version uses `--viz none` for non-video headless training instead of the legacy `--headless` flag. Playback emits backbuffer warnings/errors at shutdown, but the saved video decodes successfully and a middle frame shows the robot.
