# Independent scientific episodes in native GPU laboratories

Protocol 2 gives each world a separate public client, command budget, instrument
job epoch, terminal evaluation and physically applied episode-boundary reset.
Other labs retain their poses, targets, command cursors and outstanding jobs when
one lab resets. Active worlds continue physically evolving with their controllers.

This is a scientific-skill interface. Navigation, grasping and transport still
use odometry and IK reference skills. It is not learned manipulation,
arbitrary-layout qualification or a complete Arena manager/runner adapter.

## Actions, observations and scores

Commands are `weigh`, `inspect_support`, `withdraw_support`, `elastic_test` at an
explicit negative force, and `accept_result`. Syntactically valid actions remain
selectable when scientifically unwise. Premature acceptance returns device
refusal. Every attempt consumes budget. The system never forces acceptance in
the last slot or inserts recovery. Exhaustion truncates only its world, unscored.

Public observations keep the five-field envelope: id, revision, status, released
observations and own command history. Added episode/instrument-state events
identify epoch, budget and freshness. A current mass can still be biased. The
constitutive-domain flag does not certify balance loading or scientific validity.

Terminal evaluation and reward arrive separately, after the episode ends. Reward
is one only for operational completion, independently valid mass/assay and contact
within the workstation-monitor limit; otherwise zero. The evaluator uses authored
8 g truth. Numerical assays are not empirical materials validation.

Reset requires the current terminal revision. It clears only that world's old
measurements/jobs and physically restores its initial robot, specimen and support.
Closed journals and rewards remain available. Fatal manipulation/contact errors
can still stop the shared worker; general physical fault isolation remains open.

## Evidence

`reports/native-session-fixture-001` ran two worlds with two episodes each.
World 0 deliberately attempted acceptance until its budget expired. The other
three episodes used a public-sensor reference controller. Result: **three valid
episodes, one unscored truncation**, zero monitored workstation contact, and both
resets preserving the other world's immediate state. One reset occurred while
another world was active. Its independent audit now passes **70 checks**, including
the added independent acquisition-quality checks for every released mass.

The coordinator finished physics before its new audit module was available.
That postprocessing error is retained. Standalone auditing subsequently checked
the completed raw evidence without rerunning physics.

The complete mobile/Gym run `reports/native-session-mobile-001` has finished:
**three valid archive completions and one deliberate budget truncation**, with a
passed **74-check audit**. Both physical resets occurred while the other lab was
active and preserved its immediate state. Both monitored workstation-contact
peaks were zero. It executed 112,064 physics steps in 2,053.2 seconds after startup
and settling, including camera/IO overhead. This is not a speed comparison.

`reports/native-session-local-agents-002` finished both full mobile workflows with
the actual cached Qwen3-14B NF4 checkpoint. One conclusion was valid; the other
accepted a biased **2.948 g** reading for an authored **8 g** specimen without
inspecting support. Its **53 execution/provenance checks pass**, with status
`invalid_science`. All nine selected commands were delivered exactly; there was
no scripted repair. Nine model calls used 11,168 input and 4,680 output tokens.
Contexts were independent; inference through the shared checkpoint was serialized.
This headless run has recorded SDK poses and decisions, not camera frames.
Attempt 001 was interrupted while waiting for the GPU lease; no experiment or
model inference ran. Its record is preserved. Attempt 002 has a detached owner.

`reports/native-session-arena-fixture-001` passed **77 checks**, exercising the
actual upstream `PolicyBase` through typed Gym observations/actions in native
physics. Three episodes were valid and one deliberately exhausted its budget.
`reports/native-session-provider-refusal-001` passed **42 checks**: a −50,000 N
request exceeded the nonlinear solver's bracket, was refused publicly, and both
worlds subsequently completed valid nonlinear jobs. Their actual loaded/released
contact observations are independently checked. This is a reduced constitutive
instrument, not a deformable-contact or fracture simulation.

`reports/native-session-boundary-trace-002` passed **80 checks** for the current
version-4 journal. Terminal results close after the final integration/contact
check. Terminal/reset poses have dedicated snapshots with updated kinematics;
fast failures are not lost between periodic samples, and equal-step boundary
records remain distinct. The first boundary-recording prototype is retained at
`native-session-boundary-trace-001`. Both are balance fixtures, not additional
complete mobile executions.

`reports/native-plan-campaign-001` now qualifies a local model's own initial
procedure in four complete mobile labs. Qwen3-4B chose a six-command plan and
declined rehearsal. All four final cases completed with valid scientific scores;
the independent campaign audit passed **95 checks**. It corrected the three
supported cases to fresh 8.000 g readings and also applied its conservative
intervention in the clear case. One planning call used 556 input / 239 output
tokens and 3.74 seconds of inference. Robot skills remain reference controllers.
This is not adaptive per-case scientific decision-making or rehearsal benefit.
The optional rehearsal-use branch was not taken in this run. A six-check qualification
also rejected four altered-evidence cases for the auditor; actual model and physics records remain unchanged.

## Run and inspect

For model-authored initial plans, use the local-only campaign launcher:

```bash
python3 scripts/run_native_plan_campaign.py --checkpoint 4b --cameras \
  --output reports/native-plan-campaign-my-run
python3 scripts/audit_native_plan_campaign.py reports/native-plan-campaign-my-run
python3 scripts/qualify_native_plan_auditor.py reports/native-plan-campaign-my-run \
  --output reports/native-plan-auditor-my-run
```

The local model authors the initial procedure and chooses whether to spend one
physical rehearsal. If requested, development observations alone are supplied
for revision. The final plan executes unchanged in separate frozen evaluation
cases. The simulator and checkpoint use the GPU sequentially, allowing actual
camera capture during physics. The command budget equals the submitted plan
length: a refused last acceptance truncates the episode; it never causes a
replacement recovery. Scientific validity is independently scored afterward.

The launcher freezes both case sets before planning. The default development
stage is the balance fixture; final execution is the full mobile workflow. Use
`--development-stage workflow` for full-workflow rehearsal. `--final-stage balance`
is an explicitly smaller integration check. The model can decline rehearsal;
that is recorded, and does not qualify use of the rehearsal branch or demonstrate
a rehearsal benefit. Each output directory is new, and all calls, refusals,
source snapshots, costs and owned shutdowns remain available for re-audit.

Use fresh output directories. Waiting for the GPU lease is not physical execution.

```bash
vendor/IsaacLab/.venv/bin/python scripts/qualify_native_session.py \
  --stage workflow --profile reset --interface gym --command-budget 12 \
  --cameras --output reports/native-session-my-qualification

python3 scripts/run_native_session_agents.py \
  --checkpoint 14b --thinking --stage workflow --num-worlds 2 \
  --command-budget 12 --physical-cases configs/native-session-development-cases.json \
  --output reports/native-session-my-local-agents

python3 scripts/audit_native_session.py reports/native-session-my-qualification
python3 scripts/serve_research.py --port 8788 --operator
```

The [native lab wall](http://127.0.0.1:8788/?view=nativeLabs) shows latest cameras,
measurements, per-episode outcomes, truncation reasons, rewards, command counts,
original journal links and hash-bound audits. Recorded trajectories span episodes;
resets introduce real discontinuities. Camera frames are not reconstructed.
Human evaluator routes must never become model inputs.

## Python/Gym interface

```python
from labenv.native_session_client import NativeLabSession
from labenv.native_gym import NativeScientificEnv

with NativeLabSession("reports/native-session-custom", num_worlds=1,
                      episodes_per_world=2, command_budget=12) as session:
    env = NativeScientificEnv(session.client(0))
    for episode in range(2):
        observation, info = env.reset()
        terminated = truncated = False
        while not (terminated or truncated):
            # Replace this deliberately fallible random policy with your agent.
            action = env.action_space.sample()
            observation, reward, terminated, truncated, info = env.step(action)
    env.close()       # Does not terminate other worlds or the shared owner.
    session.wait()   # Confirm actual worker exit.
```

Stable action ids: 0 weigh; 1 inspect; 2 withdraw; 3–7 assay at −30, −100, −1000,
−10000, −50000 N; 8 accept. There is no validity action mask. Typed observations
contain measured values, presence/freshness flags, numerical-domain status,
epoch/budget/revision and last device outcome. The full public envelope is also
in `info`; terminal evaluation appears only when the episode ends.

For the expanded loading-recovery capability, construct
`NativeScientificEnv(client, recovery=True)`: action 9 requests an actual
contact-checked regrasp/reseat. IDs 0–8 and the default nine-action space remain
compatible. See [physical recovery and its Gym qualifier](native-placement-recovery.md#gym-action-interface).
This action does not withdraw support or acquire a measurement automatically.

One owning session holds the GPU process/lease. Independent environments may run
in different CPU controller threads. Closing one environment leaves others alive.
Observation timeouts never restart workers. Final-file fallback requires a
confirmed exited owner, protecting against a rebound local endpoint.

`reset(seed=...)` seeds Gym's RNG, not the already frozen physical cases.
Mid-episode reset is refused: finish or explicitly abort at a released boundary
first. Provision enough episodes up front. This bounded interface is not an
unrestricted drop-in for trainers that reset arbitrarily.

Reliable scientific diagnosis by local agents, full Arena manager/runner integration,
broader recovery, native adaptive campaigns, useful Cosmos diagnosis and calibrated
biology/materials providers remain in the overall tracker. No comparative
rehearsal improvement is inferred from interface qualification.

The optional `--interface arena-policy` qualification uses the actual upstream
`PolicyBase` with the typed Gym observations and stationary actions. It freezes
the imported upstream base and our public-sensor policy. Both its CPU contract and
native fixture qualification pass. This is separate from the stock
Arena manager/runner integration, which remains open for complete mobile labs.

Use `--process-provider hyperelastic --profile provider-refusal` for the nonlinear
range-refusal check. Python owners select `process_provider="hyperelastic"`.
Every syntactically valid command remains selectable; an unsupported numerical load is device
feedback, not an automatic diagnostic or a silent adjustment of the requested load.
