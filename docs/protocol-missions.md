# Protocol, operation and scientific-validity missions

This extension turns the two modular rooms into a bounded evaluation ladder. It separates protocol correctness, operational completion, deadline compliance and scientific validity. There is deliberately no combined success percentage.

## Implemented task levels

| Level | Agent input and responsibility | Evaluation |
|---|---|---|
| Execution | Authored protocol and prescribed plan; operate the configured room | Custody, process gates, completion, actions and elapsed time |
| Compilation | Authored procedure and capability inventory; submit a plan before device actions | Complete step coverage, prerequisite order, compatible instrument bindings, time-unit conversion and design requirements |
| Operational adaptation | Same interface with an incomplete specimen-release fixture or prolonged reader outage | Recover and reinspect, or substitute a reader; retain scientific prerequisites and finish within the 900-second benchmark target |
| Experimental interpretation | Complete acquisition, retrieve measurements, submit a scientific interpretation | Materials: measured mass normalization, candidate recommendation and evidence scope. Biology: control-normalized yields, uncertainty, ranking and independent-repeat requests |

There are two domains, four levels and two public partitions: 16 cases. Two deterministic policies produce 32 runs. Evaluation cases change the materials source campaign, biological lysate and fault magnitude/duration. They share procedure structure and are not a confidential or distributionally independent test set.

**Level four currently assesses interpretation and next-experiment requests, not execution of a newly selected independent experiment.** General literature-to-protocol extraction, free-form recipe optimization and closed-loop room-scale discovery remain future work. The earlier bounded selection/mapping campaigns remain separate tasks.

## Scientific and protocol grounding

- [BEAR](https://doi.org/10.1126/sciadv.aaz1708) grounds printing, weighing, compression and recorded outcomes. The materials response uses author-reported energy divided by the separately retrieved mass in kilograms. It does not infer toughness from rigid-body contact forces or equate a machine-coordinate integral with specimen toughness.
- [Cell-free expression optimization](https://doi.org/10.1038/s41467-020-15798-5) grounds the biology context and released fluorescence data. The planning exercise uses a 10.5 µL reaction volume. The A/B conditions, blank/positive roles, three-preparation requirement and 160/130 µL budgets are explicit authored benchmark constraints, not a complete reconstruction of the paper's recipes.

The authored protocols use controlled language. The reference compiler is a transparent parser for that language; passing this task does not establish unrestricted natural-language comprehension. Biological planning arithmetic is scored separately from the fixed published outcome replay. A valid plan does not cause the simulator to predict yields for its proposed wells. The benchmark does not claim that the planning fixture's A/B conditions generated the source dataset.

## Causal failure and recovery

The facility backend now supplies an inspection observation after the inspection job finishes. It reports residual material in millimetres under an explicitly declared geometry-fixture model. The tolerance is 0.5 mm. The development/evaluation incomplete-release fixtures report 2.0/3.5 mm respectively. These are authored contact/interface test assumptions, **not camera measurements, reconstructed print defects or calibrated material mechanics**.

A failed inspection leaves `inspection_valid=false`, which blocks weighing and compression even if the nominal dependencies have completed. The agent must dock at the release station, invoke `retry_release`, and perform another inspection. A retry command does not itself authorize measurement. The retry budget is one per specimen. An unrecoverable fixture remains rejected after the retry. Measurement validity is therefore affected by observed operational state rather than by merely following the sequence.

The material defect is not exposed in the initial public task or observations. The backend holds the injected fixture; the agent sees its inspection result only after acquisition. The biological reader outage is an announced instrument availability condition; it is not represented as an unknown fault. Quarantine locations remain available through ordinary custody actions, but automated replacement and successful partial-campaign completion are not implemented.

## Plan and agent boundary

`MissionSession` is the common action boundary for deterministic policies and HTTP agents:

1. Read the public task, procedure, design requirements and capability inventory.
2. Submit `{"action":"submit_plan","plan":...}`. At most three attempts are permitted.
3. Execute the accepted plan with the facility action interface. Process commands must use a station permitted by the submitted plan. State, custody, resource and device checks still apply.
4. For the interpretation level, retrieve released results with `read`/`read_page`, then submit `{"action":"submit_science","submission":...}` once.

Runtime dependency gates and the scheduler permit concurrency; an accepted topological plan is not forced into a serial execution order. Durations and prerequisites are validated against trusted requirements, so a submitted plan cannot weaken them.

Scientific scores use measurements actually released through successful read commands. Repeat reads are deduplicated by job; they do not manufacture independent replicates. Science submission is final, and its score is evaluator-only. Post-completion reads remain allowed within the action budget, while new processing is rejected. Invalid actions also consume a separate bounded interface budget.

Public observations omit source bindings, injected fixture definitions and evaluator reports. Run an external agent against the loopback API without repository/report access for a meaningful information boundary. Python in the same process is **not a security sandbox**. The published case definitions are visible to developers.

The 900-second target is an evaluation criterion: late episodes are reported as late rather than being forcibly truncated at that instant. Discrete process durations and travel speed are benchmark assumptions. Neither timeline should be advertised as measured physical throughput.

## Baselines and comparisons

Both policies use the same controlled-language compiler, inventory, robot-skill contracts and scientific calculations:

- **Fixed:** commits to the first compatible fluorescence reader and does not retry failed specimen release. It still supports concurrent device jobs and ordinary dependency scheduling.
- **Adaptive:** permits compatible reader substitution and one release retry followed by reinspection.

This is a deterministic capability ablation, not a claim about LLM superiority. Negative scoring tests separately exercise missing controls, insufficient replicates, wrong units, excessive resource use, invalid instrument bindings and unsupported scientific conclusions. The biology arithmetic baseline reuses the existing normalization utility; its correctness also relies on the separate source-validation tests. Baseline-versus-scorer agreement alone is not independent scientific validation.

Report each case's protocol validity, operational completion, deadline compliance, elapsed time, action count, rejections, release retries and scientific metrics. Include failures. Do not interpret the deliberately restricted fixed policy as the strongest classical planning baseline.

## Reproduce

```bash
python3 -m unittest discover -s tests -q
python3 scripts/run_protocol_benchmark.py
```

Prepared source datasets are required as described in the team runbook. The matrix writes fresh `reports/protocol-benchmark/summary.json` and individual traces. It records code and configuration hashes, marks running/failed status explicitly and requires all adaptive-reference cases to pass their applicable checks. An expected fixed-policy failure is a benchmark observation, not an infrastructure failure. Use a different `--output` directory to retain a separate run.

Start an external-agent session:

```bash
python3 scripts/serve_protocol_benchmark.py --domain materials --level operational_adaptation --port 8784
# Alternatively:
python3 scripts/serve_protocol_benchmark.py --domain biology --level experimental_interpretation --split evaluation --port 8784
```

`GET /observe`, `GET /actions`, `POST /step` and `POST /reset` use the existing loopback transport. The endpoint retains the shared 16 KiB request limit; the largest scientific submission in this matrix is 10,456 bytes. There is no evaluator-report route. Session evidence is saved under `reports/protocol-server/` and must not be supplied to an evaluated agent.

## Remaining gates

- Add literature excerpts with independently curated interpretations and genuinely different protocol structures; freeze prompts before evaluation.
- Execute well-level recipes with volume conservation and independent preparation identities, then connect only scientifically supported outcome models.
- Replace the declared inspection fixture with image/geometry observations from Isaac and validate an actual release action.
- Connect full mobile navigation/manipulation rather than report operational contracts as embodied evidence.
- Execute adaptive experiment selection and independent confirmation, with explicit provisioning and budgets.
- Run LLM policies and stronger classical scheduling/planning baselines through the same interface, recording model/prompt/version, tool calls, seeds and costs.

The current work establishes executable benchmark contracts and causal validity gates. It does not establish SOTA performance, general scientific discovery, validated biological dynamics or sim-to-real transfer.

## Recorded acceptance checkpoint

The initial matrix passes all 16 adaptive-reference cases across development/evaluation (32 runs including the fixed comparator). Both policies submit valid plans in all cases. The adaptive policy completes all 16 within the modeled deadline. The fixed policy completes 14, with 12 within deadline: two materials cases stop on failed inspection; two biology cases finish late after waiting for the designated reader. Both policies pass all four scientific interpretation cases. These are deterministic, authored-case results—not LLM results or evidence of broad generalization.

The regression suite passes 88 tests. The full traces and hash manifests are in [the matrix summary](../reports/protocol-benchmark/summary.json). Physical fixture evidence from earlier checkpoints is unchanged and does not qualify the new inspection/release contracts.

## Bounded rehearsal tool

Before committing a plan, call `rehearse` with `plan`, `trials` (integer 1–4), and `recover_release` (boolean). At most three batches are available per session. Candidate revisions share the same authored rehearsal worlds; the final world is never cloned into rehearsal. Operational/scientific state and resources in the final episode remain unchanged. Rehearsal uses dummy process outcomes and cannot retrieve published scientific results.

The tool evaluates instrument bindings with the existing deterministic scheduler and an optional release-retry strategy. It does not accept arbitrary controller programs or synthesize new diagnostic actions. Fault distributions are explicit engineering assumptions; these are serial contract runs, not GPU physics or a calibrated predictive twin. Wall time and trial action counts are reported.

Run `python3 scripts/demo_rehearsal.py` for paired candidate evaluations in both domains. See [dated build milestones](build-log.md).
