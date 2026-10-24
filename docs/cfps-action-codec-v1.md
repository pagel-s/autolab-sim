# Structured commands for the unchanged CFPS Gym environment

`labenv/cfps_action_codec_v1.py` provides an exact one-to-one command layer over
the existing337 Gym actions. It reads only the released recipe identities and
context order, reuses the existing catalog, and does not inspect target outcomes.
All111 recipes, both control acquisitions, analysis, recommendations and
abstention remain available. Nothing is ranked, masked or automatically repaired.

```python
import json
from labenv.cfps_gym_v1 import CFPSLysateTransferEnv
from labenv.cfps_action_codec_v1 import CFPSActionCodecV1

env = CFPSLysateTransferEnv()
observation, _ = env.reset()
public = json.loads(observation['public_json'])
codec = CFPSActionCodecV1(public)

command = {'action': 'acquire_controls', 'context': 'PS'}
observation, reward, terminated, truncated, info = env.step(codec.encode(command))
assert info['executed_command'] == command
```

Commands use exact existing fields: `acquire_controls(context)`;
`acquire_recipe(context, recipe_id)`; `analyze()`; `recommend(recipe_id)`; and
`abstain(reason)`. Pass full recipe IDs from the released observation, not indices
or prefixes. `codec.commands()` returns all337 commands in the unchanged Gym
order; `decode(index)` and `encode(command)` are inverses. Rebuild the codec for
a differently configured environment; context order determines integer mapping.
Only exact fields and explicit strings are accepted. Aliases, extra parameters,
ambiguous contexts/recipes, boolean/float indices and partial IDs are rejected.

Raw Gym action336 carries the fixed interface-authored reason
`Policy selected explicit Gymnasium abstention action336.` The codec preserves
it exactly; arbitrary authored reasons cannot be encoded losslessly and are
rejected. This reason is not a model explanation. The lower-level campaign API
has a separate free-text abstention interface; this codec does not change Gym.

Encoding a premature recommendation or an acquisition after budget exhaustion
still succeeds: the unchanged environment produces its actual refusal and
charges a decision. Cached reads keep zero acquisition cost; analysis produces
no new observations; termination/truncation and reward remain unchanged. The
codec does not execute an action by itself. It is not an authenticated source
validator or actor filesystem sandbox.

Focused tests round-trip all337 commands and actually step each one against
the original Gym catalog; compare complete structured/integer trajectories;
exercise supported and refused recommendation, acquisition refusal, cache,
analysis, termination, truncation, all six context orders and invalid inputs.
They use the three original checksum-pinned CSVs already required by the
[existing Gym task](cfps-gym-v1.md). This is a historical-data interface check,
not a model run, new biological experiment or physics qualification.
