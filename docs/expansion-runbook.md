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
test, and is now selectable in the full-cell runner using `--model-endpoint`, `--remote-model`, and `--remote-model-revision`. Credentials are read from `AUTOLAB_AGENT_API_KEY`. It was not part of the original 4B frozen comparison and has now been qualified against an actual local 14B NF4 deployment; provider usage is retained without inventing missing token counts. No provider credentials
were found or printed; no paid model calls have been made.

## Frozen comparison result and development follow-up

`validity-20261020-v1` finished all 12 cases: 0/4 scientifically valid in each condition. All 12 decoded video/trace audits passed. The local agent repeated diagnostics until its 64-call cap. Four separate GPU rehearsal batches ran, but no benefit was demonstrated. Do not omit these failed episodes from presentation.

The optional `--evidence-history` flag is a new development harness: it exposes the remaining global call budget and the last twelve commands **with their outcomes**. It is not part of the frozen comparison; any subsequent runs must have distinct output directories and be labelled development.

## Qualified native NVIDIA integrations

Cosmos3-Edge runs natively in `.venv-cosmos3` using the pinned Transformers source
revision in `reports/cosmos-native-runtime.json`. Docker and a Hugging Face token
were not required for this public checkpoint. Free-form reasoning exhausted the
384-token budget; the direct mode also produced schema-invalid answers. Keep
those attempts. `vision-choice-v1` is a separate, prospectively frozen three-class
probe; Cosmos and Qwen both abstained on all six views in both modalities. Those
views cover two physical scenes. Do not equate abstention with incorrectness when
an image cannot establish load-bearing contact.

Arena's native environment is `vendor/IsaacLab-Arena/.venv`. Setup uses its pinned
lockfile and workspace CMake/Ninja; no system packages were changed. See
`reports/arena-native-runtime.json`. The upstream 20-step smoke passed but completed
no episode. Our balance task then passed at 4, 16 and 64 environments through the
real Arena builder/reset/step/termination path. See `integrations/arena/README.md`
for the tested interface and remaining scientific-agent integration gates.

## Mobile development evidence

`reports/mobile-arm-006/execution.mp4` is the visually checked wheel-driven arm
transport/docking clip: 3.57 mm, 0.90 degrees, zero workstation contacts. It includes
a small arm motion, not a specimen transfer. Pickup trials exposed unstable
reaching on the original lightweight base. Failed attempts remain in the reports.
The pickup extension tests physical finger contact, tray support, parking brakes
and driven stabilizer feet. `--start-docked` is explicitly a reset-based manipulation
debug mode; passing it would not establish a navigation-plus-transfer workflow.

The larger base design is informed by [Clearpath's Ridgeback specifications](https://clearpathrobotics.com/ridgeback-indoor-robot-platform/)
(135 kg, 960 × 793 mm footprint), while retaining an authored differential-drive
mechanism and dimensions; it is not a Ridgeback model. [NIST's stability study](https://www.nist.gov/publications/mobile-manipulator-stability-measurements)
provides context for treating arm/base load distribution as a real qualification
problem. Neither source validates our dynamics parameters or controller.

The larger local-agent experiment is being prepared with official Qwen3-14B,
revision `40c069824f4251a91eefaf281ebe4c544efd3e18`. The NF4 endpoint script binds only
localhost and retains actual token usage, revision and grammar assistance. It has
not yet run or demonstrated an improvement; the existing 4B comparison remains
unchanged. A local mock transport test is distinct from model/runtime qualification.

### Parallel physical arm rollout qualification

```bash
OMNI_KIT_ACCEPT_EULA=yes ACCEPT_EULA=Y vendor/IsaacLab-Arena/.venv/bin/python \
  scripts/qualify_parallel_arms.py --num-envs 4 --output reports/parallel-arms-new
```

`parallel-arms-001` passed four independent bounded joint targets, three phases
and two resets (4,320 physics steps, 2,347 environment-steps/s excluding startup).
Gravity is active; PD control has a declared 0.04 radian tracking tolerance.
This is a robot dynamics/controller check, not a sample-handling episode or
complete laboratory rehearsal. It does not establish collision avoidance.

The scripted full-cell recovery control `reference-cell-support-002` now passes
physical completion and scientific scoring with no unintended contacts. It is
not an LLM result. The single-articulation mobile mount also passes relative-pose
checks, but pickup is not qualified until the complete contact transfer passes.

### Reproduction handoff

Prepared native runtimes can execute the engineering suite sequentially:

```bash
python3 scripts/reproduce_physical_qualifications.py \
  --output reports/reproduction-on-this-machine --full-cell
```

The wrapper checks both exit status and result artifacts, because simulator
shutdown can conceal a Python failure. It preserves logs and never overwrites
previous runs. `reports/reproduction-command-preflight` validates command assembly
only. A run on another machine remains required before claiming reproduction.

### Larger local-model deployment

Pinned Qwen3-14B revision `40c069824f4251a91eefaf281ebe4c544efd3e18` downloaded
successfully. Its isolated NF4 endpoint passed a real constrained HTTP inference
(`agent-14b-endpoint-probe.json`). CUDA allocation at load was 9.97 GB; total GPU
use alongside one running Isaac mobile qualification measured 13,150 MiB on the
16,376 MiB RTX 4080. This is a memory/transport check, not agent competence.
The separate frozen comparison is
`benchmarks/full-cell-measurement-validity-qwen14b-v1.json`.

## Current sequential follow-ups

`reports/expansion/qwen14b-validity-20261020-v1/status.json` records the active non-thinking study. `reports/expansion/followup-queue-20261020-v5/status.json` waits for its terminal state, then executes a real mobile-agent episode, validates independent Arena worlds, runs native Cosmos against the actual full-cell environment with and without raw camera input, and finally qualifies bounded-thinking inference and runs its separately specified comparison. One Isaac application runs at a time. Infrastructure failures stop dependent work; agent and physical failures remain reported outcomes. The queue freezes its implementation and checks service process identity before a graceful model switch.

Do not edit frozen source while these studies run. The thinking study is an exploratory development follow-up, with explicitly different output-token limits; it is not a retrospective replacement for earlier results.

Full-route scripted mobile replay: http://127.0.0.1:8785/reports/mobile-manipulation-019/execution.mp4

LLM mobile replay, once recorded: http://127.0.0.1:8785/?run=full-cell-mobile-agent-001

The mobile model chooses among all public waypoints, then stage-appropriate grasp/deposit skills. Exact simulator odometry and privileged IK are disclosed assistance. It is not a general navigation policy.

## Readiness acceptance

Run `python3 scripts/check_lab_readiness.py --strict` to inspect evidence-backed gates. It writes `reports/lab-readiness.json` and returns nonzero while required evidence is missing. A successful component does not silently satisfy a broader integration requirement. Full robot rehearsal, same-world mobile scientific handoff, numerical process/device coupling and external-host reproduction are explicitly open until measured.

No presentation media work is queued. Raw physical run recordings remain diagnostic evidence. Tomorrow's figure concept is noted in `docs/expansion-status.md`, with no new figure-generation task.

## Same-world and full-workflow stretch validations

The current queue includes these new physical gates before the final model comparison:

- `mobile-scientific-reference-001`: navigate from origin, dock, grasp and deposit, read mass from actual pad contact, invoke a bounded GPU elastic assay, and check the conclusion. The solver is an instrument-level event; it does not deform the rendered rigid specimen.
- `full-cell-mobile-agent-001`: the same world with real LLM command selection. Independent physics and analytical scoring remain outside the model prompt.
- `full-cell-elastic-reference-001`: fixed-arm workflow loads both specimens, recovers a biased weighing, invokes the GPU solver only behind verified instrument-loading gates, retrieves and archives results.
- `arena-scientific-isolation-001`: selective interventions and resets in 16 worlds.
- `full-cell-cosmos-{instrument,vision}-001`: native Cosmos chooses actions in the actual full cell. Vision sees raw camera pixels, without HUD or evaluator labels.
- `full-robot-rehearsal-001`: the agent can select up to two plan recipes, each executed in independent clear/shared development worlds; a separate `full-cell-whole-robot-rehearsal-001` consumes the public findings. This is sequential whole-workflow rehearsal, not a parallel whole-lab throughput claim.

These names are intended outputs, not claims of passing results. Inspect their actual status and `check_lab_readiness.py`. The queue retains failed physical outcomes and does not substitute a scripted result for a failed agent.

## Tomorrow: one-command experiments

The new launcher owns its model service, keeps each run in a new directory, checks for competing GPU jobs, and closes its own service afterwards. Command construction is checked; its own end-to-end launch still needs qualification after the active queue finishes.

```bash
# Preview exact commands without using the GPU
python3 scripts/run_lab_experiment.py --scenario materials --thinking --rehearsal full_robot --dry-run

# Full-cell materials experiment, with independent physical workflow rehearsal
python3 scripts/run_lab_experiment.py --scenario materials --thinking --rehearsal full_robot

# Biology interpretation and repeat-policy decisions
python3 scripts/run_lab_experiment.py --scenario biology --thinking

# Same-world mobile delivery, contact weighing and numerical assay
python3 scripts/run_lab_experiment.py --scenario mobile

# Native Cosmos actions using raw camera observations in the full cell
python3 scripts/run_lab_experiment.py --scenario materials --cosmos
```

Run one at a time. The launcher refuses to compete with the validation queue. The console at http://127.0.0.1:8785/?view=live observes the active run. Each launch records its exact model revision, commands, logs and scores in `reports/launches/<run-id>/manifest.json`; raw run artifacts appear under `reports/runs/<run-id>/`. Scientific failure is a possible benchmark result, never silently turned into a successful experiment.

Launcher defaults match named validation cases: nominal materials uses seed 621 and clear support; full-robot rehearsal uses a separate final seed 901 with shared support; biology uses seed 512; Cosmos uses seed 631 with shared support. Override `--seed` and `--support` for new tests, which are new cases rather than already-qualified demonstrations. These defaults do not imply that pending queue cases passed.

## Final native-runner and launcher checks

`reports/expansion/post-queue-20261020-v1/status.json` waits for queue v5 and its model service to finish. It then runs the native Arena policy adapter across 16 alternating clear/shared-support worlds and 32 completed episodes, checks the actual `success_rate` metric, and executes a fresh nominal experiment through the operator launcher. A GPU file lock protects the Arena check. No presentation or figure generation is part of these checks.

## Completed 14B non-thinking comparison

`qwen14b-validity-20261020-v1` completed at 2026-10-20 21:05 UTC. Direct, extra-reasoning and diagnostic-rehearsal conditions each achieved 3/4 operational completions and 1/4 scientifically valid completions. Four actual independent GPU rehearsal batches ran. This is a negative rehearsal-benefit result on four authored development cases, not a statistical equivalence result. Keep the earlier 4B 0/4-per-condition result as a separate study; model, quantization and evidence-history harness differ.


## 2026-10-21 recovery and operator validation

The original worker processes were absent on inspection, although queue files still said running. Their status is now explicitly interrupted; the cause is unknown. Do not restart queue v5 over its existing directories.

`reports/expansion/local-completion-20261021-v1/status.json` records the recovery worker. It first runs the one-command nominal launcher, then completes all seven unfinished thinking-agent cases. The five finished original cases are retained, with the interrupted sixth attempt preserved separately. The only original runtime delta is an additive allowlist for elastic readout fields; source equality and this exact delta are checked before continuation. The model service restart is disclosed. The final combined report requires exactly all twelve declared case/condition pairs.

Passed new integration evidence:
- `reports/runs/full-cell-mobile-agent-001/results.json`: real LLM mobile delivery, contact weighing and elastic assay, scientifically valid.
- `reports/runs/full-cell-elastic-reference-002/results.json`: two physical instrument jobs and independent elastic scoring; attempt 001 retained as an API failure.
- `reports/arena-policy-runner-001/qualification.json`: native runner, 16 worlds, 32 episodes, success rate 1.0, reference sensor policy.
- `/tmp/autolab-regression-20261021.log`: 139 regression tests passed; retained repository copy is in `reports/readiness-software-20261021/`.

After the validation worker releases the GPU, run:

```bash
python3 scripts/run_lab_experiment.py --scenario materials
python3 scripts/run_lab_experiment.py --scenario mobile
python3 scripts/run_lab_experiment.py --scenario biology --thinking
python3 scripts/run_lab_experiment.py --scenario materials --thinking --rehearsal full_robot
python3 scripts/run_lab_experiment.py --scenario materials --cosmos
```

These are experiments, not promises of model success. Inspect operational and scientific scores separately. Biology repeat selection and Cosmos/whole-workflow final execution currently include agent failures. Do not replace them with reference-policy success in reporting.

Read-only live inspection: `http://127.0.0.1:8785/?view=live`. Launcher manifests supply a run-specific replay URL. This console does not require a second Isaac application. Interactive manual physics control should wait until the experiment owns no GPU resources.


The launcher qualification completed successfully (`lab-launcher-qualification-001`): 34 model calls, both specimens archived, correct source ranking, contact masses within 0.000005%, zero unintended contacts, and owned model service stopped with return code 0. The live console catalog was checked through its actual HTTP endpoint.

A separate pending controller regression, `reports/motion-recovery-20261021/status.json`, waits until the thinking comparison releases the GPU. It replays a retained blocked pickup with the original route, then tests omitting the global transit for compression-station pickup on all three affected traces. This candidate is not yet applied to the environment and does not alter the frozen study.


The completed thinking comparison is `reports/expansion/local-completion-20261021-v1/combined-comparison.json`; its `failure-audit.json` verifies each score against its original run and independent evaluator artifact. Scientific-valid counts are direct 1/4, extra reasoning 2/4, rehearsal 1/4. This is a small authored development set, with no demonstrated rehearsal advantage. The original terminal menu constrains the agent to ranking choices after archival; late abstention/reopening is not evaluated.

For the user-approved local-only acceptance scope:

```bash
python3 scripts/check_lab_readiness.py --local --strict
```

A nonzero exit currently also includes pending controller-regression and actual Cosmos metadata-persistence checks. Second-machine reproduction remains recorded but is excluded by `--local`.


## Final controller run

The guarded compression pickup is applied. It skips the global detour only within 8 mm of the station's retreat and only for an explicitly opted-in station. Configured transits remain active elsewhere. Contact, lift, collision and placement checks are unchanged. A fresh physical regression completed with one explicitly recorded placement retry; the real LLM runner has no automatic recovery policy.

Current validation worker: `reports/expansion/final-setup-20261021-v1/status.json`. Final fresh comparison: `reports/expansion/final-controller-20261021-v1/status.json`. Do not edit runtime Python or configuration files while this worker is active: hashes are checked before every job.

The launcher now exposes the specimen-order variation used in the benchmark:

```bash
python3 scripts/run_lab_experiment.py --scenario materials --seed 623 --support clear --swap-materials --thinking --rehearsal contact
```

All full-workflow rehearsal trial reports are included in the research console. Replay accepts either a unique run name or its complete report path, so repeated trial names across plans remain distinguishable.
