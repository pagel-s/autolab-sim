# View, interact and replay

The local research console is at **http://127.0.0.1:8785/** while its server is running.
It binds only to this machine. It is a human review surface with evaluator access;
benchmark agents must use their restricted mission interfaces instead.

## Open the console

From the repository root, for saved traces and interactive measured replay:

```bash
python3 scripts/serve_research.py --port 8785
```

For live Isaac contact physics and camera rendering, using the qualified local runtime:

```bash
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/serve_research.py --live --port 8785
```

The live command uses the existing accepted Isaac runtime configuration. It needs
an available NVIDIA GPU and takes time to initialize. Stop the previous server
with Ctrl+C before switching modes on the same port. Keep the terminal running.
The page explicitly labels live physics versus measured replay. No cloud hosting
or API key is required for this viewer.

## What to try

1. **Run overview:** inspect completed and failed development runs. The Valid column
   counts scientifically valid submissions, not merely completed episodes.
2. **Agent replay:** choose a run and episode, press Play trace, or step through
   with Next/Previous and the slider. Inspect the actual request, feedback,
   released observations, recorded model response and final evaluator outcome.
   Download episode exports JSON. Full-cell runs also include real Isaac camera video synchronized with the action trace. Playback omits inference and discrete-event instrument waits; older runs have trace replay only.
3. **Interactive balance:** reset a shared-support case, inspect support, withdraw
   support, reweigh and accept. Withdrawal makes the old reading stale; reweigh
   updates it. Try accepting immediately after a reset to see why completion is
   not validity. Live mode executes these actions in Isaac with a scripted support
   actuator and updates the camera. Replay mode uses stored physical measurements.
4. **Camera evidence:** inspect the 24 synchronized recorded views and provenance.
   These images have independent contact labels for evaluation. They have not yet
   been evaluated by Cosmos.

The interactive balance is a diagnostic fixture. For the complete fixed-arm cell,
open **http://127.0.0.1:8786/** after starting the separate server below.
This is a real Isaac robot simulation, not physical hardware. The larger mobile
rooms still lack qualified locomotion/manipulation integration.

## Recommended replays

- `full-cell-materials-20261020T173935Z-a2b8a9`: physical placement fault detected
  and recovered; correct ranking after reseating and weighing, 190.2-second video.
- `full-cell-materials-20261020T174333Z-247197`: reversed candidate assignments
  and seed 302; correct recommendation changes to sample-1, 172.5-second video.

- `full-cell-materials-20261020T172329Z-369bc1`: complete two-specimen Isaac
  operation and correct scientific ranking; 27 LLM calls, 172.5-second video.
- `full-cell-biology-20261020T173340Z-c57592`: complete three-plate Isaac
  operation with two rejected placements recovered; 46 LLM calls, 273.5-second
  video. Operational completion only; no biological scientific submission.


- `materials-qualification-20261020T154351Z-52f72b`: deterministic engineering
  control. Accepting an unsupported weighing reverses the ranking; correcting
  support restores the source-data ranking. Neither episode is an LLM result.
- `materials-agent-20261020T155452Z-6f3a02`: Qwen3-4B with the public calculator.
  Direct and rehearsal-access conditions give valid recommendations. Extra
  reasoning accepts a biased mass and chooses the wrong material. The successful
  rehearsal-access agent **does not call rehearsal**, so this is not evidence of
  rehearsal benefit.
- Earlier material runs are retained: the v2 lifecycle interface confused the
  agent; v3 fixed task completion but revealed a factor-1000 units error. The
  calculator in v4 uses only released measurements, never private true mass.

## Run a fresh materials experiment

```bash
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/run_materials_agent.py \
  --model-path .cache/models/models--Qwen--Qwen3-4B-Instruct-2507/snapshots/cdbee75f17c01a7cc42f958dc650907174af0554
```

Stop the live viewer before running a separate Isaac experiment on this machine; concurrent application startup stalled during qualification. Restart the viewer afterward. Each run writes a new
`reports/runs/materials-agent-<UTC>-<id>/` directory with source snapshots, model
responses, tool feedback, provenance and independent scoring. Refresh the console
when a new run finishes. Model weights are local cache files, not stored in Git.
The selected BEAR pair and placement are development cases, not a blind test.

To reproduce the frozen placement comparison, add:

```text
--evaluation-spec benchmarks/materials-placement-evaluation-v1.json
```

That runs four placement/support combinations in each of three conditions.
The placement specification was committed before execution (`5815947`). The
published material pair is reused, so these cases are not a held-out materials
benchmark. Refresh Run overview after completion to load the new trace set.

For the separate GPU rehearsal API qualification:

```bash
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/qualify_gpu_rehearsal.py
```

This deterministic qualification does not call an LLM. Its evidence is stored
under `reports/gpu-rehearsal/` and is not an agent episode in the replay selector.


## Operate and record a complete physical robot cell

Stop other Isaac applications before starting either command (the replay-only
server on 8785 can remain running). The cell server keeps Isaac alive:

```bash
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/serve_robot_cell.py --domain materials --port 8786
```

Open http://127.0.0.1:8786/, select an action and press Execute. Inspect a sample,
pick it, place it on a device, start/await/read its job, and continue to its next
station. Reset restores the scene. Controls expose public workflow preconditions;
physical contact checks still determine whether an operation succeeds. Camera
updates after each action. Choose `--domain biology` for the three-plate cell.

For an autonomous run with the local LLM:

```bash
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/run_full_cell_agent.py \
  --domain materials --public-affordances --constrained-choices \
  --model-path .cache/models/models--Qwen--Qwen3-4B-Instruct-2507/snapshots/cdbee75f17c01a7cc42f958dc650907174af0554
```

Use `--domain biology --seed 501` for biology. Add `--fault misaligned_load`
to test recovery from a physical placement error. For materials,
`--swap-materials --seed 302` reverses the published specimen assignments and
changes placement jitter to test candidate-order sensitivity. New directories under
`reports/runs/full-cell-*` contain MP4, prompts/responses, public traces, source
snapshots and compressed evaluator evidence. Public affordance filtering and
numbered-choice decoding are explicit harness assistance, not a raw-model result.
The v3 mask also keeps a verified sample loaded until its pending measurement.
The model still selects actions; no reference policy takes over failed episodes.
Materials scientific scoring checks contact mass against the source and evaluates
the final energy-per-mass ranking. Biology currently scores operational completion
and result retrieval, not a scientific recommendation. No rehearsal advantage is
claimed for these exploratory full-cell runs.

Detailed qualifications and retained failures: [physical-cell agent runs](full-cell-agent-runs.md).

### Watch execution and decisions together

The Agent replay view presents recorded Isaac video beside the selected command
and the previous tool feedback. Press **Play video**, use 1×/2×/4× speed, or jump
to a rejected action, the following response, or the final decision. Current-action
feedback stays pending until its recorded end time; the full trace and evaluator
outcomes remain available in the expandable details below. Command selection is
recorded evidence, not a generated rationale. This is replay, not live inference.

Recommended recovery example:
http://127.0.0.1:8785/?run=full-cell-materials-20261020T173935Z-a2b8a9

Verified in the browser: 960×720 video decodes and advances (190.2 s duration),
the recovery chapter shows the rejected placement as prior feedback, and the
selected pick command remains pending until execution completes.
