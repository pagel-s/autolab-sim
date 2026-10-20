# Expanded experiment runbook

All commands run from the repository root. One Isaac application owns this GPU
at a time. Stop the human-operated cell before starting an experiment; the
non-GPU research console may remain running.

## Watch

- Autonomous camera + decisions: http://127.0.0.1:8785/?view=live
- Mobile-base qualification video: http://127.0.0.1:8785/reports/mobile-base/execution.mp4
- Recorded run selection: http://127.0.0.1:8785/

Live frames are atomic PNG snapshots, refreshed during physics. The image holds
while inference runs. Once the run ends the view labels the final image as such.
This is an observer, not a controller. The MP4 becomes playable after finalization.

## Planning and execution

Use the pinned model path in a previous run's `model_path` field. Example:

```bash
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/plan_with_gpu_rehearsal.py \
  --model-path .cache/models/models--Qwen--Qwen3-4B-Instruct-2507/snapshots/cdbee75f17c01a7cc42f958dc650907174af0554 \
  --condition rehearsal --output reports/planning/unique-name
```

Supply `--planning-record reports/planning/unique-name/public-planning.json` to
`run_full_cell_agent.py`. Never pass `planning-evaluation.json` to an agent.
The planner can choose useful or useless tests, emit malformed actions, or finish
without rehearsal. Preserve all of these outcomes. The planning phase currently
runs before execution; mid-execution branching and whole-robot rehearsal are open.

`run_expansion_batch.py --model-path <path> --batch-id <unique-name>` runs mobile,
biology and the frozen 12-case materials comparison sequentially. Use
`--skip-qualifications` only when separately retaining those qualification runs.
It deducts actual planning calls from the common 64-call execution budget. It
records actual token costs rather than assuming equal caps imply equal costs.
At completion it writes CSV, JSON and plot summaries. An agent returning a wrong
answer is a recorded result; a script finishing does not imply scientific success.

## Biology interpretation

The public calculator normalizes 237 source formulations using local backgrounds
and the global ORI reference. It exposes a numerical top-ten shortlist and missing
replicate counts. The LLM chooses a top formulation and whether to request fresh
independent repeats. A separate scorer checks the decision against released data.
This is calculator-assisted interpretation, not autonomous statistical-method
selection. Repeat requests do not create new biological data.

## Physical extensions

- `qualify_mobile_base.py`: differential wheel drives, privileged waypoint control,
  contact monitoring of chassis/wheels/casters and actual camera video. No arm,
  mobile manipulation, lidar navigation or arbitrary obstacle planning yet.
- `qualify_elastic_process.py`: batched Warp axial elastic finite elements,
  analytical compliance, energy balance, refinement and domain checks. Numerical
  verification is not experimental validation. It must not replace published
  nonlinear compression outcomes without a separately validated constitutive model.
- `integrations/arena/balance_task.py`: authored task using actual upstream task,
  completion and metric APIs. Runtime scene assembly/evaluation remains pending.

Warp's [FEM documentation](https://nvidia.github.io/warp/v1.17/domain_modules/fem.html)
and [elasticity example](https://github.com/NVIDIA/warp/blob/main/warp/examples/fem/example_mixed_elasticity.py)
provide the broader route to multidimensional physics. The implemented provider
is deliberately limited to its tested one-dimensional equations.

## Vision comparison

The official [Qwen3-VL checkpoint](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct)
is pinned in `reports/vision-baseline-model.json` after download. Export requests
with `export_vision_requests.py`; run `run_visual_baseline.py` separately for
`--modality instrument` and `--modality vision`. Run `score_visual_diagnosis.py`
only after predictions are saved. Invalid model JSON is retained, not silently
converted to abstention or corrected using evaluator labels.

For Cosmos, start a compatible local/SSH-forwarded server following the
[official runtime instructions](https://docs.nvidia.com/cosmos/latest/cosmos3/quickstart_guide.html),
then use `run_vision_endpoint.py --model <served-id> --revision <pinned-revision>
--requests <public-jsonl> --output <new-directory>`. This connector does not start
or qualify the server. Alternatively, the official `vendor/cosmos/cookbooks/cosmos3/reasoner/run_with_transformers.ipynb` supports native Transformers. `setup_cosmos_native.py` creates an isolated Python 3.13 environment; `run_cosmos_native.py` consumes the same public requests. The pinned source archive avoids fetching repository history. Native inference qualification is still pending.

## Submission and reproduction

Retain the prepared-code commit and dated run provenance. Another team machine
must reproduce a contract and physical case before claiming portability. The
four-minute demo should show: scientific question, actual command/evidence,
failed or questionable measurement, agent response, final result, and the complete
comparison including costs and failures. The one-page summary must distinguish
physical contact, published outcomes and numerical-process models. A rehearsal
advantage is an empirical result to test, not a promised feature.

An optional mobile payload test is available with
`qualify_mobile_base.py --payload --output reports/mobile-payload-<unique-name>`.
It monitors a freely supported 75 g load during navigation; no fixed attachment
or sample teleport is used during motion. The initial load is placed by scene
reset, so passing this test does not qualify autonomous loading/unloading.

## Scientifically consequential full-cell comparison

`--balance-support clear|shared` adds the same diagnostic interface in both cases.
Only the evaluator knows the initial support condition. `inspect_support` reads
an instrumented support sensor; `withdraw_support` retracts the fixture;
`reweigh` replaces the active released mass and records its previous value.
Withdrawal after a completed weighing invalidates that reading until reweighed.
The final score checks freshness as well as mass accuracy and ranking.

`qualify_cell_support.py` verified the physical mechanism by directly placing a
specimen at reset: an accepted 2.496 g specimen read 1.690 g with shared support,
and 2.496 g after withdrawal. This fixture qualification is distinct from robot
transport, which the full-cell comparison must exercise.

Use `run_expansion_batch.py --spec benchmarks/full-cell-measurement-validity-v1.json
--skip-qualifications --model-path <path> --batch-id <unique-name>` for the frozen
12-episode scientific comparison. The earlier planning-transfer specification
remains available but is not evidence that this new comparison has run.

## First biology and visual-baseline results

The new biology episode completed physical work with zero unintended contacts,
but failed both top-candidate selection and independent-repeat requests. This is
not a successful scientific run.

Qwen3-VL-2B-Instruct abstained on all six evaluation views in both image-assisted
and instrument-only conditions (two underlying scenes, three views each). Both
had Brier score 0.29. This is zero decision coverage, not perfect diagnosis.
Manual review also found unsupported visual claims in instrument-only responses;
that evidence-text error is not included in the numeric diagnosis scorer.

For a second machine, run the read-only `preflight_reproduction.py --output
reports/reproduction-preflight-<host>.json` with that machine's Isaac Python.
A successful preflight is not a physical smoke test. The batch summary also
audits decoded MP4 frame counts and trace/video interval alignment separately
from scientific scores.

Dated milestones are indexed in `reports/expansion-milestones.json`. Entries
identify whether their timestamp came from the run report or the local artifact
modification time. Do not present a file timestamp as experimental timing.

The remote text-model transport (`labenv/remote_model.py`) has a local mock-server
test, and is now selectable in the full-cell runner using `--model-endpoint`, `--remote-model`, and `--remote-model-revision`. Credentials are read from `AUTOLAB_AGENT_API_KEY`. It was not part of the frozen comparison and has not been qualified against a live external deployment; provider usage is retained without inventing missing token counts. No provider credentials
were found or printed; no paid model calls have been made.

## Frozen comparison result and development follow-up

`validity-20261020-v1` finished all 12 cases: 0/4 scientifically valid in each condition. All 12 decoded video/trace audits passed. The local agent repeated diagnostics until its 64-call cap. Four separate GPU rehearsal batches ran, but no benefit was demonstrated. Do not omit these failed episodes from presentation.

The optional `--evidence-history` flag is a new development harness: it exposes the remaining global call budget and the last twelve commands **with their outcomes**. It is not part of the frozen comparison; any subsequent runs must have distinct output directories and be labelled development.
