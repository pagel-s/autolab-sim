# Configurable agent environment, version 1

The materials episode can now be driven through `reset`, `observe`, and `step`, either in Python or through a loopback HTTP API. The rule baseline uses exactly this interface. It chooses actions from returned observations and cannot submit placement evidence, instrument readiness, identities, results, or rewards.

This is a **skill-level agent environment**. Physical robot skills use true poses and IK internally. It is not yet vision-based manipulation, a registered/vectorized Gymnasium environment, or a learned controller. Biology now has a contact-based carrier/drawer adapter and recorded fluorescence provider; see [biology and agent evaluation](biology-and-agent-evaluation.md).

## Run an episode

Use the existing Isaac installation and the locally cached BEAR archive described in [the materials guide](materials-episode.md).

```sh
./scripts/run_agent.sh configs/materials.environment.json nominal 101 --exercise-reset
./scripts/run_agent.sh configs/materials.environment.json misaligned_load 23
./scripts/run_agent.sh configs/materials.shifted.environment.json nominal 103
./scripts/run_agent.sh configs/materials.environment.json identity_uncertain 37
```

The wrapper checks the JSON status, not just Isaac's process exit code. The harness writes a `running` marker before launching the simulator so an old success cannot be mistaken for a fresh result. Evidence lives in `reports/agent-environment/`.

## Connect an agent

Start the server in one terminal:

```sh
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/serve_agent.py --port 8782
```

Then use the dependency-free client from another terminal:

```sh
python3 scripts/agent_client.py
python3 scripts/agent_client.py --run-baseline
```

The server starts with a reset episode. To run another episode, call `AgentClient().reset()` first. Reset uses the harness's configured seed and fault; the HTTP caller cannot change them.

| Endpoint | Request | Response |
|---|---|---|
| `GET /observe` | None | Public structured observations |
| `GET /actions` | None | Strict JSON action schema |
| `POST /step` | Action object | Observation, reward, terminated, truncated, info |
| `POST /reset` | `{}` | Fresh observation and API version |
| `GET /health` | None | Readiness/API version |

For example:

```json
{"action":"inspect","sample":"sample-0"}
{"action":"pick","sample":"sample-0"}
{"action":"place","sample":"sample-0","destination":"balance"}
{"action":"start_job","sample":"sample-0","step":"weigh","device":"balance"}
{"action":"await_job","job":"job-1"}
{"action":"read_result","job":"job-1"}
```

These are separate requests, not a single JSON document. `stop` truncates the episode. Extra fields are rejected. The schema is also saved as `configs/agent.actions.schema.json` for tool/function calling. No particular LLM SDK is required.

The campaign extension adds `{"action":"wait","seconds":60}` with a numeric duration greater than zero and at most 3,600 seconds. Waiting consumes an action and advances the environment clock; it does not retrieve or finish a job automatically. Configured instrument downtime is exposed as half-open `[start, end)` windows. A job cannot start if its requested interval overlaps downtime. Multiple samples use distinct handles and archive slots, and physical station occupancy is checked before movement. The old learned Q table is explicitly restricted to its original single-sample task; the LLM action menu includes every sample.

Python calls use Gymnasium-style tuple semantics:

```python
from labenv import LabEnvironment, load_scenario
from labenv.isaac_backend import IsaacBackend

env = LabEnvironment(load_scenario("configs/materials.environment.json"), IsaacBackend())
try:
    observation, info = env.reset(seed=101)
    observation, reward, terminated, truncated, info = env.step(
        {"action": "inspect", "sample": "sample-0"}
    )
finally:
    env.close()
```

`terminated` indicates task success or an unrecoverable backend execution failure; inspect `info.code`. `truncated` indicates action-budget exhaustion or an agent stop. Invalid requests receive a rejection and consume one action. A completed episode requires reset before another step. Reward is 1 for completion, -0.05 for rejection, and otherwise 0 in the supplied configuration.

## What is configurable

`materials.environment.json` binds independent files and providers:

- **Workflow:** a topologically ordered dependency graph. Version 1 starts with `identify`, ends with `archive`, and supports independently named measurement steps.
- **Layout:** installed USD assets, instance IDs, translations, and robot base position. The adapter rebuilds station references from this configuration at reset. Rotation and multiple samples are explicitly rejected in this version.
- **Devices and bindings:** capabilities, accepted sample types, readiness gates, and which installed device may satisfy each workflow capability.
- **Motion profile:** station load frames, grasp/lift/retreat offsets, frame-relative transfer waypoints, robot orientation, and starting joint positions.
- **Outcomes:** a support-force weighing estimate or a bound BEAR experimental record, independently of the action controller.
- **Episode settings:** initial XY jitter, action budget, rewards, and structured observation mode.

`materials.shifted.environment.json` changes only the layout reference. Its balance is translated +20 mm in X; it uses the same workflow, agent policy, and motion profile. This tests configuration-driven scene assembly and frame-relative movement. It does **not** prove arbitrary layouts are reachable or collision-free. Larger changes may need a new motion profile or a future planner; unsupported routes are rejected before executing them.

The adapter protocol is in `labenv/contracts.py`. `IsaacBackend.move_tcp()` preserves a lower-level Cartesian controller seam. An embodied RL task can use that seam while reusing workflow/outcome state, but will still need its own action spaces, sensor observations, reset distribution, collision costs, and vectorization. It is intentionally not exposed as a shortcut in the current agent API.

## Observation and evaluator separation

Public observations contain opaque sample handles, observed labels after inspection, reported locations, placement acceptance status, device capabilities/status, job status, workflow progress, elapsed time, and remaining action budget. A completed measurement is released by `read_result`; hidden reference metadata is not included.

True poses, initial random offsets, fault labels, force/placement evidence, dataset row metadata, raw backend errors, and scientific reference data remain in the trusted evaluator report. There is no HTTP endpoint for that report. The server saves evaluator traces after each action and before reset in `reports/agent-server/<session>/`; these files are not served to the client. Python object access is not a security sandbox: run agents in a separate process with only the HTTP interface, and do not grant them access to the repository/evaluator output when measuring hidden-state performance.

Identity inspection currently uses a simulated structured-label observation, not OCR. A failed physical placement releases the gripper but leaves placement unverified. The agent must decide to regrasp/retry or stop; the environment does not automatically recover. The rule baseline makes one retry from the returned rejection. Unknown identity causes that baseline to stop before pickup.

## Physical and scientific limits

The established materials limitations still apply: estimated contact parameters, one rigid handling proxy, open-pan balance, TCP-based clearance proxy, scripted IK paths, and recorded compression replay without fracture. The interface does not turn these into calibrated device models. The renderer and evaluator traces are currently diagnostic artifacts rather than agent vision observations.

## Acceptance evidence (2026-10-18)

At the materials API checkpoint, eighteen software tests passed. Real Isaac runs passed the nominal workflow with repeated reset (seed 101), agent-chosen regrasp/retry after misalignment (23), identity rejection followed by an agent stop (37), and a +20 mm balance translation with unchanged policy/motion profile (103). A separate HTTP client also completed all 13 nominal actions, after testing forged-evidence rejection and reset. The server was stopped after validation. See `reports/agent-environment/validation-summary.json` for trace locations. These checks establish this baseline's operation; they are not LLM scores or evidence of general layout robustness.
