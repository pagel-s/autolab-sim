# Balance-support Arena integration — current qualification

New [furnished-room Gym/Arena development](../../docs/furnished-room-gym-arena.md)
adds a public Gymnasium VectorEnv, concurrent own-room resets, terminal-observation
preservation and a prepared upstream runner qualification. CPU contracts are
tested; SDK import and native full-room execution remain unqualified pending
specific Omniverse license approval. This external bridge does not register the
mobile scene inside Arena's manager/action-manager environment.

The separate native scientific Gym bridge now has an opt-in tenth action for
physical regrasp, preserving the nine legacy action IDs/default space. See
[its qualification and limits](../../docs/native-placement-recovery.md#gym-action-interface).
The existing upstream policy fixture remains on the legacy space; expanded Gym
support does not establish complete mobile Arena manager/stock-runner integration.

Pinned upstream: `dc775643623c501a755fa372613051a06733ee0b`.
The native `uv` route runs in `vendor/IsaacLab-Arena/.venv`, isolated from the
robot-cell runtime. The upstream 20-step zero-action smoke exited 0; it completed
no episode and is not a policy-success result. CMake 3.31.10 and Ninja 1.13.2 were
installed inside the workspace for the `egl-probe` build. cuRobo is not installed.

`qualify_balance.py` builds through `ArenaEnvBuilder.make_registered`, then uses
the actual `IsaacLabArenaManagerBasedRLEnv.reset/step` and task termination logic.
Four, sixteen and sixty-four environments passed two explicit fixture resets:
shared support never passed, and commanded withdrawal produced termination in
all environments. Evidence: `reports/arena-balance-002`, `arena-balance-16`, and
`arena-balance-64`. The first v3 tensor-shape failure is retained separately.

The adapter uses v3 `normal_force_matrix_w.torch`; these are **normal contact
forces**, not total friction-inclusive forces. The static horizontal fixture
makes that sufficient for its load-sharing check. Filters are ordered pan then
external support. Pan error >5%, external normal force >1 mN or sample speed
>1 mm/s prevents success. Those are authored benchmark tolerances.

The measured 16/64-environment rates are about 1,087/2,562 environment steps/s,
including two resets and stepping but excluding startup/build. This primitive
fixture benchmark is not a throughput claim about robot laboratories.

Current bounded capabilities include a public instrument observation/action
interface, per-world command/reset isolation, measurement freshness and scientific
termination, and the upstream reference-policy runner. Runtime evidence is linked
below. Robot embodiment, complete GPU-batched laboratories, independent LLM agents
and cross-machine reproduction remain open for this integration.

Run with the isolated Arena Python and `OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y`:
`integrations/arena/qualify_balance.py --output <new-directory> --num-envs 4`.

## Scientific instrument interface qualification

`scientific_interface.py` exposes `inspect_support`, `withdraw_support`, `reweigh`
and `accept` over the real contact sensor and kinematic support actuator. The
command applies to the whole batch; this is not a robot action space or learned
policy. Truth mass is used only by the separate evaluator.

`reports/arena-scientific-001/qualification.json` passed 16 environments and two
resets: biased readings fail scientific scoring, support movement invalidates
readings, stale acceptance is rejected, fresh recovered readings pass, and the
Arena automatic reset clears lineage. Physical restoration alone cannot terminate
the scientific task. The qualification uses a scripted controller, not an LLM.

```bash
OMNI_KIT_ACCEPT_EULA=yes ACCEPT_EULA=Y vendor/IsaacLab-Arena/.venv/bin/python \
  integrations/arena/qualify_balance.py --num-envs 16 --scientific-interface \
  --output reports/arena-scientific-new
```

Remaining: robot embodiment connected to these commands, per-environment agent
policies, standard evaluation CLI packaging, and complete laboratory rollouts.

## Independent environment commands — qualified at 16 worlds

`command(action, env_ids=[...])` targets selected worlds, preserving all others' measurement and acceptance histories. CPU tests cover isolation and invalid-index rejection. `qualify_balance.py --scientific-interface --isolation --num-envs 16 --output <new-directory>` adds two physical tests: withdraw support only in alternating environments, verify selective scientific termination, and reset only those histories. The [physical qualification](../../reports/arena-scientific-isolation-001/qualification.json) passed at 16 worlds. This qualifies the bounded instrument fixture, not complete laboratory isolation.

## Native policy-runner integration — 32 episodes qualified

`instrument_actions.py` supplies an actual action-manager term (wait / inspect / withdraw / reweigh / accept) and public instrument observations. Commands are routed independently per environment. `instrument_policy.py` is a transparent sensor-based reference policy implementing upstream `PolicyBase`; it is not an LLM or learned robot policy.

`qualify_policy_runner.py --num-envs 16 --output <fresh-directory>` uses upstream `rollout_policy`, alternating clear/shared support fixtures, full physical reset events and scientific termination. It requires 32 episodes and the native scientific success metric of 1.0. This qualifies the standard instrument-policy path, not robot-motor control through Arena. The [recorded qualification](../../reports/arena-policy-runner-001/qualification.json) passed 32 episodes across 16 worlds with native scientific success rate 1.0. This is a transparent reference-policy result; it is not an LLM or whole-laboratory throughput result.
