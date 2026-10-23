# A runnable scientific decision environment for biology

`labenv/cfps_gym_v1.py` exposes the published-data lysate-transfer task through
Gymnasium's actual `reset`/`step` interface. It is a CPU scientific acquisition
environment. It does not simulate expression kinetics, dispensing, robot motion
or independent new biological preparations. The separately admitted local-model
campaign104 and physical plate workflow094 remain unchanged.

The scientific question is whether a recipe supported by one lysate's historical
data transfers to two other contexts under a limited acquisition budget. The
source and matching rules are in[the task contract](cfps-hero-workflow-contract-v1.md).
The environment retains all111 shared recipes and all337 discrete choices. No
action mask removes unavailable acquisitions or premature recommendations; they
produce actual contract refusals.

## Run and configure

Use the CPU/USD Python environment, which currently has Gymnasium1.3.0. The three
pinned input CSV files must be present in`.cache/active_learning_cell_free`.
Their exact SHA256 values are checked by the source importer.

```python
import json
from labenv.cfps_gym_v1 import CFPSLysateTransferEnv, TransferConfig

env = CFPSLysateTransferEnv(config=TransferConfig(
    conditioning="AB", targets=("PS", "DH5"),
    acquisition_budget=8, decision_budget=14,
), render_mode="ansi")

observation, info = env.reset(seed=17)
public = json.loads(observation["public_json"])
print(public["objective"])

# Acquire the first target's existing matched background/reference controls.
observation, reward, terminated, truncated, info = env.step(0)
print(info["executed_command"], info["public_response"])
print(env.render())
env.close()
```

Change the conditioning context and the two other targets explicitly to test
AB→PS/DH5, PS→AB/DH5 or DH5→AB/PS. Context order changes the documented action
mapping. Reset seeds initialize the Gym interface; **they do not generate new
source data or biological replicates**. Reset clears the prior episode's acquired
evidence. New task configurations require their own evaluation; the existing
actual-model run remains its original AB→PS/DH5 experiment.

| Action | Operation |
|---|---|
|0,1|Acquire the existing matched controls in target context0 or1|
|2…223|Acquire a recipe group: recipe index`(action-2)//2`, target index`(action-2)%2`|
|224|Analyze acquired evidence; creates no new observation|
|225…335|Recommend recipe index`action-225`; refused until it and its controls are acquired in both targets|
|336|Explicit policy abstention; the authored interface reason is not presented as a model's explanation|

Recipe indices follow the sorted`candidate_recipes` list in the released
observation. The returned info includes the exact executed action, public
response and reward components. The text observation is complete and
space-checked; it is never silently truncated. A host should restrict actors to
these outputs—an in-process Python object and a public historical dataset do not
provide a filesystem security boundary.

## Reward and stopping rules

Each decision costs0.001 and each new historical acquisition costs0.01 by
default. A cached reread costs a decision but no acquisition credit. A supported
terminal recommendation earns its **acquired worst-target matched-reference
ratio**. Abstention and unresolved truncation earn zero terminal utility. The
returned reward is utility minus those declared costs. Local-reference ratios
are not absolute protein-yield comparisons across contexts.

The reward never reads a hidden catalog optimum or unacquired target outcome.
It is a training utility for this historical task, not scientific validity,
empirical confidence or a discovery metric. A refusal still consumes one
decision. Reaching the decision limit truncates with`final=None`; the environment
does not append an analysis, recommendation or abstention. Stepping after either
termination or truncation refuses until reset.

## Validation boundaries

`tests/test_cfps_gym_v1.py` actually executes every one of the337 actions on fresh
episodes, checks their mapping against the existing actor, independently checks
acquired-data reward arithmetic and tests refusals, cached reads, reset,
truncation and three context configurations.

`scripts/qualify_cfps_gym_v1.py --output reports/MY-FRESH-GYM-QUALIFICATION`
runs the real Gymnasium environment checker and authored acquisition fixtures on
the pinned data. It separately recomputes the terminal ratio/reward from released
readings and exercises three actual isolated`SyncVectorEnv` instances. That
vector test is **sequential CPU source-task stepping**, not native GPU-batched
physical laboratories or independently trained agents. Its output records actual
owned/Gym Python sources, runtime versions, source inputs, checker warnings and
rollout bytes. No model inference or learned-policy performance is asserted.
