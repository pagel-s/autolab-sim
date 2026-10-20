# Rehearsal experiments: execution and remaining integration

Recorded 2026-10-20. These are exploratory experiments, not a frozen final benchmark.

## Executable pipeline

From the repository root, using the installed Isaac Python environment:

```sh
export OMNI_KIT_ACCEPT_EULA=yes
vendor/IsaacLab/.venv/bin/python scripts/measure_balance_support.py
vendor/IsaacLab/.venv/bin/python scripts/pilot_rehearsal_llm.py
vendor/IsaacLab/.venv/bin/python scripts/run_contact_agent.py
vendor/IsaacLab/.venv/bin/python scripts/run_contact_agent.py --live
python3 scripts/summarize_contact_agents.py
python3 -m unittest discover -s tests -q
```

GPU and local HTTP tests need host permissions unavailable in a restricted sandbox.
The runners overwrite their respective report directories; archive reports before
repeating experiments. They do not start a persistent background service.

The default agent is the locally cached Qwen2.5-1.5B-Instruct at revision
`989aa7980e4cf806f80c7fef2b1adb7bc71aa306`. The comparison runner accepts
`AUTOLAB_MODEL_PATH` for another compatible local Transformers causal language model.
Model replacement requires a new recorded experiment, not relabeling existing results.

## What the experiments measure

1. **Contact qualification:** eight independent fixtures share the same simulation
   world. Each 8 g specimen rests partly on a balance pan and partly on a separate
   support. Contact forces, not an injected scalar bias, generate the under-reading.
   Retracting the support restores the balance reading. This is not a throughput
   benchmark or a demonstration of eight parallel robotic laboratories.
2. **Initial pilot:** twelve actual LLM episodes, with development observations
   automatically supplied in the rehearsal condition. Four-action cap; extra
   reasoning adds a model call. Results cannot establish an equal-budget advantage.
3. **Agent-selected rehearsal comparison:** 24 episodes, three conditions, four
   evaluation placements and two initial states (shared support and clear support).
   All conditions have six model calls and a 256-output-token cap per call.
   Extra reasoning spends its first call deliberating. Rehearsal access permits
   two agent-selected candidate action sequences against separate development
   fixtures. It is optional: not using it is a result.
4. **Live comparison:** the same interface, but final support withdrawal and force
   measurements execute in Isaac. The actuator is scripted; no arm performs this
   diagnostic. Development rehearsal still replays physical measurements.

The comparison specification is written before inference. Raw prompts, outputs,
tool feedback, input/output tokens and model-call latency are retained. Generation
is greedy. Token caps are equal; actual token use and inference costs are not.
Final placements have already been used during development and are not a blind
test set. Rehearsal tools nevertheless have no access to final episode state.

## Validity and limitations

Acceptance alone is insufficient. A valid submission requires a current reading,
no external support and mass error within 5%. The live evaluator independently
measures support contact; it does not trust the actuator's completion flag alone.
These tolerances are benchmark assumptions, not calibrated balance specifications.
Private evaluator scores never enter tool feedback.

The first pilot obtained 0/4 valid direct submissions, 0/4 with extra reasoning,
and 2/4 with supplied rehearsal evidence. In the subsequent replay comparison,
valid submissions were 0/8, 4/8 and 4/8 respectively. No agent called the available
rehearsal tool in that comparison. In the live comparison, all three conditions
scored 4/8: all clear-support cases passed and all shared-support cases failed.
Again no agent called rehearsal. This does **not** demonstrate a rehearsal benefit.
See raw reports and `reports/contact-comparison.csv` for results and costs.

The original contact task asks for trustworthy mass. It does not yet test an end-to-end
candidate ranking, experimental discovery, literature interpretation or a mobile
robot campaign. The physical sample is a rigid handling proxy. Published material
curves in the existing scientific adapter remain separate from these fixtures.

## Required remaining work

The maintained goal now specifies [acceptance gates for autonomous quality
control, Cosmos diagnosis, Arena integration and observation-to-intervention
episodes](hackathon-plan.md#ambitious-extensions-and-acceptance-gates).
These are intended extensions; the experiments below do not qualify them.

| Integration | Current state | Completion evidence required |
|---|---|---|
| Agent-selected rehearsal | Implemented for contact replay; available in mission contracts | A capable agent chooses useful rehearsals and revises execution without a prescribed recovery |
| Live diagnostic | Isaac support actuator and load measurement | Qualified robot release/reweigh skill connected to the mission API |
| Scientific consequence | Two-record BEAR mission with live weighing, released published energy, calculator and scored LLM recommendations | Independent cases, more source pairs, mass constraints and uncertainty-aware conclusions |
| Comparative evaluation | Local small-model exploratory runs | Independent frozen cases, stronger agent, repetitions and cost-controlled analysis |
| Biology transfer | Existing protocol and operational rehearsal contracts | Actual LLM comparison with controls, accounting and scientific interpretation |
| GPU-parallel rehearsal | GPU PhysX qualification passed for 1/8/32 contact fixtures with isolated intervention; [measurements](gpu-contact.md) | Four-case GPU rehearsal API and reset tests now pass; wire it into agent runtime and repeat performance measurements |
| Cosmos diagnosis | Camera/contact capture, public request exporter and independent scorer built; model not integrated | Pinned runnable model and comparison against withheld contact truth; see [visual diagnosis](visual-diagnosis.md) |
| Arena compatibility | Not implemented or claimed | Adapter against an actual pinned upstream API and a passing integration run |
| Demo | Local interactive balance, agent trace viewer and 24 camera observations; see [console](research-console.md) | Full workflow video, synchronized replay and results figure |

Work order: qualify a stronger agent's tool use; connect the diagnostic to the
literature-backed materials mission; freeze unseen evaluation cases; run the
three-way comparison; then biology transfer and the GPU/vision/Arena extensions.
These extensions remain intended scope. They are not marked complete by adding
placeholder adapters or by using NVIDIA rendering.


## 2026-10-20 — stronger local model and scientific consequence

Qwen3-4B-Instruct-2507 is pinned at `cdbee75f17c01a7cc42f958dc650907174af0554`.
Twelve live diagnostic development episodes still passed only clear-support cases
(2/4 per condition). Nine subsequent materials episodes, across three interface
versions, exposed lifecycle ambiguity and numerical unit errors before reaching
valid recommendations. All runs remain under `reports/runs/` with source snapshots.

The material mission compares two published BEAR records. Their true normalized
energies are approximately 2672.53 and 2688.93 J/kg. A real shared-support contact
reduces candidate A's measured mass by about 15.9%, making it appear superior.
A deterministic diagnostic reference restores the correct ranking. Shapes are
rigid handling proxies and compression energies are published replay; this is
not simulated fracture or a new materials discovery.

The v4 interface provides a read-only calculation tool equally to all conditions.
Its results use public measured mass, including any bias, and cannot certify a
measurement. Direct: valid B. Extra reasoning: invalid A. Rehearsal access: valid
B, **without choosing rehearsal**. These are one selected pair/placement per
condition with greedy generation and 16-call/384-token caps. They do not establish
causality or generalization. In v2 the rehearsal agent called rehearsal but did
not finish; this unsuccessful use is also preserved.

Some model explanations claim statistical significance without supporting
replicates. The current grader does not evaluate that claim. Scientific validity
here is the explicitly limited conjunction of completed submission, valid masses,
correct arithmetic and correct source-pair ranking—not a full uncertainty audit.


## Frozen placement comparison

Specification `benchmarks/materials-placement-evaluation-v1.json` was committed
as `5815947` before execution. Report:
`reports/runs/materials-agent-20261020T161102Z-3f2df9/results.json`.
The same two source records were tested with four new placement/support
combinations: support under A, under B, under both, and under neither. These are
new physical conditions, not independent material records or a confidential test.

| Condition | Valid / completed episodes | Rehearsal requests | Inference seconds |
|---|---:|---:|---:|
| Direct | 4 / 4 | 0 | 85.88 |
| Extra reasoning | 1 / 4 | 0 | 29.78 |
| Rehearsal access | 4 / 4 | 0 | 80.26 |

All conditions had the same 16-call and 384-output-token-per-call caps. Actual
costs differ, as the table shows. The additional-reasoning instruction consumed
one call and produced shorter subsequent responses. The faulty cases failed in
that condition; the clear control passed. This is not evidence that reasoning
in general harms performance, or that rehearsal helps: the rehearsal tool was
never selected. Four cases and one greedy run per condition do not support a
statistical generalization. The frozen specification and full transcripts are
retained; no interface tuning was performed during this comparison.

GPU rehearsal is separately qualified with four live parallel cases and repeated
resets. The LLM comparison above still used the measured-replay rehearsal backend.
That earlier Cosmos-Reason2 access check returned `GatedRepoError`. It is
superseded by the Cosmos3-Edge runtime check below; no HF token is needed for
the replacement public checkpoint.


## Cosmos3 replacement runtime check — 2026-10-20

The archived Reason2 HF collection redirects to Cosmos3. Anonymous access to
[nvidia/Cosmos3-Edge](https://huggingface.co/nvidia/Cosmos3-Edge) succeeds; pinned
revision `344d602b128d1bbdacb43b08d0a3626f46343e29` is not gated. The current
Transformers 5.10.4 does not recognize `cosmos3_edge`. NVIDIA's official reasoner
notebook uses `vllm/vllm-openai:cosmos3`. This host has Docker installed but the
current account cannot access its daemon, and non-interactive sudo requires
additional authentication. No container or Cosmos inference ran. The working
Isaac environment was not upgraded. See [the recorded check](../reports/cosmos3-runtime-check.json).
The remaining dependency is a compatible authorized runtime, not a token.
