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
   Download episode exports JSON. This is trace replay, not a video or rerun.
3. **Interactive balance:** reset a shared-support case, inspect support, withdraw
   support, reweigh and accept. Withdrawal makes the old reading stale; reweigh
   updates it. Try accepting immediately after a reset to see why completion is
   not validity. Live mode executes these actions in Isaac with a scripted support
   actuator and updates the camera. Replay mode uses stored physical measurements.
4. **Camera evidence:** inspect the 24 synchronized recorded views and provenance.
   These images have independent contact labels for evaluation. They have not yet
   been evaluated by Cosmos.

The interactive balance is a diagnostic fixture. The two-material scientific
missions are currently available as agent traces, not as a human-controlled
multi-instrument laboratory. No orbitable full-room viewer or video recording is
implied by this console.

## Recommended replays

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
