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

Complete mobile/Gym qualification is running in `reports/native-session-mobile-001`.
Local-only actual-model validation is queued in `reports/native-session-local-agents-001`.
Neither is a passing result yet.

## Run and inspect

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

One owning session holds the GPU process/lease. Independent environments may run
in different CPU controller threads. Closing one environment leaves others alive.
Observation timeouts never restart workers. Final-file fallback requires a
confirmed exited owner, protecting against a rebound local endpoint.

`reset(seed=...)` seeds Gym's RNG, not the already frozen physical cases.
Mid-episode reset is refused: finish or explicitly abort at a released boundary
first. Provision enough episodes up front. This bounded interface is not an
unrestricted drop-in for trainers that reset arbitrarily.

Complete mobile qualification, successful local agents, Arena integration,
broader recovery, native adaptive campaigns, useful Cosmos diagnosis and calibrated
biology/materials providers remain in the overall tracker. No comparative
rehearsal improvement is inferred from interface qualification.

The optional `--interface arena-policy` qualification uses the actual upstream
`PolicyBase` with the typed Gym observations and stationary actions. It freezes
the imported upstream base and our public-sensor policy. Its CPU contract test
passes; physical qualification remains pending. This is separate from the stock
Arena manager/runner integration, which remains open for complete mobile labs.
