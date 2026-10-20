# LLM execution in physical robot cells

Development evidence recorded 2026-10-20. These runs use the local
Qwen3-4B-Instruct-2507 checkpoint and actual Isaac fixed-arm cells. They are
separate from the earlier isolated balance diagnostic and from the larger
mobile-room contracts.

## What executes

The LLM selects public robot/device commands. Isaac executes Franka joint motion,
contact-based grasps, sample transport, support/placement verification, collision
monitoring and (biology) driven loading drawers. Materials weighing is derived
from contact force. Compression energy and cell-free fluorescence come from
pinned published records. Instrument waiting advances the discrete-event clock;
fracture, chemical reactions and biological kinetics are not simulated.

Robot skills use internal privileged-state IK. This evaluates skill-level
operation, not learned low-level control or visual perception. Samples are
engineering proxies. The bigger mobile rooms still require a qualified mobile
manipulation backend.

## Harness assistance and failures

Unmasked free-JSON runs repeatedly invented invalid commands. A public action
mask alone did not prevent invented outputs. Numbered-choice constrained decoding
removed that syntax failure, but the agent picked a second specimen while its
only destination was occupied and stopped. The next interface included public
destination occupancy and completed the materials task.

The optional `public_workflow_affordances_v3` mask also avoids unloading an
accepted sample before its pending device measurement. This is explicit workflow
assistance, stronger than exposing all syntactically legal commands. It is not a
raw-model capability result. Stop remains available, physical checks remain
active, and no reference policy takes over failed agent runs. The exact interface
and source snapshot are retained for each episode; earlier episodes used earlier
masks. They must not be pooled as a controlled comparison.

The biology runs exposed an additional controller failure: a direct empty-gripper
move from the archive side to the incubator produced an IK failure. The updated
multi-plate configuration adds a central raised transit waypoint. Qualification of this change concerns a
configured path only; it does not establish collision-aware navigation or arbitrary
layout generalization. No collision gate or placement threshold was relaxed.

## View and reproduce

See [console and commands](research-console.md). Each `full-cell-*` run preserves:

- `results.json`: exact prompts/responses, public action trace, evaluator score;
- `execution.mp4`: actual rendered physics frames, synchronized to actions;
- `physical-evidence.json.gz`: evaluator-only contacts, poses, drawer events and errors;
- `released-measurements.json`: measurements returned through device interfaces;
- `source/` plus configuration and hashes: exact code/configuration used.

`status=completed` means the runner finished writing its report. Check
`operational_success` and `scientifically_valid` separately. A stopped or failed
agent can have a completed report. Biology currently evaluates operations/result
retrieval only; it has not submitted a scientific ranking or control-quality
judgment. No run here demonstrates an advantage from rehearsal.

The video preserves approximately real physical time at 10 fps. Inference waits
and discrete-event instrument waits are omitted. Endpoint frames add a small
amount of display time; video duration is therefore not an exact simulated-time
metric. Use `physics_steps` and the 240 Hz integration rate for physics duration.

## Recorded results

All ten development episodes are retained. Four completed their operations; the
three successful materials runs also passed their scientific-ranking score.
The six failures are development evidence, not excluded evaluation cases.
These changing configurations do not define an aggregate success-rate benchmark.

| Run (UTC start) | Domain / case | Calls | Operations | Scientific score | Physics steps | Video seconds |
|---|---|---:|---|---|---:|---:|
| [172715](../reports/runs/full-cell-biology-20261020T172715Z-5aec79/results.json) | biology / nominal | 30 | fail | not submitted | 33,864 | 142.4 |
| [173101](../reports/runs/full-cell-biology-20261020T173101Z-f96f40/results.json) | biology / nominal | 24 | fail | not submitted | 24,624 | 103.3 |
| [173340](../reports/runs/full-cell-biology-20261020T173340Z-c57592/results.json) | biology / nominal | 46 | pass | not submitted | 64,960 | 273.5 |
| [171427](../reports/runs/full-cell-materials-20261020T171427Z-82efa2/results.json) | materials / nominal | 64 | fail | fail/incomplete | 200 | 6.5 |
| [171551](../reports/runs/full-cell-materials-20261020T171551Z-684fbe/results.json) | materials / nominal | 64 | fail | fail/incomplete | 2,640 | 16.7 |
| [171745](../reports/runs/full-cell-materials-20261020T171745Z-6f296f/results.json) | materials / nominal | 64 | fail | fail/incomplete | 10,440 | 49.2 |
| [172147](../reports/runs/full-cell-materials-20261020T172147Z-c6fc2e/results.json) | materials / nominal | 9 | fail | fail/incomplete | 10,440 | 43.7 |
| [172329](../reports/runs/full-cell-materials-20261020T172329Z-369bc1/results.json) | materials / nominal | 27 | pass | pass | 40,920 | 172.5 |
| [173935](../reports/runs/full-cell-materials-20261020T173935Z-a2b8a9/results.json) | materials / misaligned_load | 29 | pass | pass | 45,120 | 190.2 |
| [174333](../reports/runs/full-cell-materials-20261020T174333Z-247197/results.json) | materials / swapped candidates | 27 | pass | pass | 40,920 | 172.5 |

The successful biology run recovered two rejected reader placements. The
materials fault run recovered one injected 12 mm placement offset before
weighing. The swapped-candidate run (seed 302) selected sample-1 instead of
sample-0, matching the reversed published-record assignment. All four successful
runs recorded zero unintended contact events. These are bounded development
checks, not robustness or generalization claims.

All ten videos passed FFmpeg decoding/frame-count checks. See
[validation metadata](../reports/full-cell-validation.json). Software regression:
120 tests passed. Browser playback of the 172.5-second nominal materials video
reached its end with readyState 4.

The live browser controls were also exercised: inspect → physical pick → reset.
The camera and public gripper state agreed, and the scene returned to its initial
state. [Recorded control check](../reports/robot-cell-console-check.json),
[camera during grasp](../reports/robot-cell-console-grasp.png). The server remains
on localhost port 8786; the replay-only server runs on 8785.
