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

The task currently asks for trustworthy mass. It does not yet test an end-to-end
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
| Scientific consequence | Mass validity scored; published curves available separately | Agent accepts/rejects a candidate ranking using released measurements and provenance |
| Comparative evaluation | Local small-model exploratory runs | Independent frozen cases, stronger agent, repetitions and cost-controlled analysis |
| Biology transfer | Existing protocol and operational rehearsal contracts | Actual LLM comparison with controls, accounting and scientific interpretation |
| GPU-parallel rehearsal | Eight simultaneous contact fixtures | Verified GPU physics configuration, independent rollouts, measured throughput and memory |
| Cosmos diagnosis | Camera/contact capture, public request exporter and independent scorer built; model not integrated | Pinned runnable model and comparison against withheld contact truth; see [visual diagnosis](visual-diagnosis.md) |
| Arena compatibility | Not implemented or claimed | Adapter against an actual pinned upstream API and a passing integration run |
| Demo | Raw traces and physical qualification evidence | Camera recording, trace-to-video synchronization and results figure |

Work order: qualify a stronger agent's tool use; connect the diagnostic to the
literature-backed materials mission; freeze unseen evaluation cases; run the
three-way comparison; then biology transfer and the GPU/vision/Arena extensions.
These extensions remain intended scope. They are not marked complete by adding
placeholder adapters or by using NVIDIA rendering.
