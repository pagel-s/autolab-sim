# Independent package and scientific-agent review

Reviewed: 23 October 2026. This is an independent research/code review, not a
qualification report. It does not upgrade pending physical runs, failed
predictors, visual-model failures or numerical tests to successful capabilities.
The [overall tracker](expansion-status.md) remains authoritative for run status.

## The package that would be useful to autonomous laboratories

The strongest contribution is a scientific-agent reliability testbed: an agent
can propose an experiment, rehearse it in physical laboratory variations,
inspect observations, revise its own execution and defend or reject the resulting
scientific conclusion. The package should expose exactly where a seemingly
successful experiment became unreliable.

This is an inference about usefulness, not a claim that any company endorses the
project. LILA describes a coupled model/tool/instrument/verifier system and
learning from experimental feedback. A reusable interface and auditable verifier
are therefore a more relevant contribution than the count of rendered devices.
[LILA technology](https://www.lila.ai/tech)

Periodic describes scientific analysis that uses sample history, related
experiments, scientific tools and competing hypotheses. Its reported XRD study
also separates held-out chemical systems and expert-informed evaluation from
pattern fitting. That motivates context and evidence interfaces here; it does
not establish our simulator's fidelity or reproduce Periodic's internal results.
[Periodic research](https://periodic.com/news/nature-is-our-learning-environment)

The concrete question is: **Can a scientific agent recognize when its experiment
cannot support its apparent conclusion, choose a diagnostic intervention, and
complete a valid revised experiment?** A negative answer remains valuable when
the failure is reproducible and precisely attributable.

## Five acceptance gates with the highest practical value

| Priority | Deliverable | Acceptance evidence |
|---|---|---|
| P0 | Consequential diagnosis and physical revision | Real model selects a fresh rehearsal and reads relevant public evidence; its own graph changes; the exact finalized graph executes in separately reserved rooms; raw force, support, custody and measurement records independently support valid or invalid conclusions. A revised graph alone is insufficient. |
| P0 | Conclusions separated from operational completion | Every episode reports complete/incomplete, monitored contact breaches, valid/invalid/unscored and measurement refusal separately. Evidence links identify the accepting observation and diagnostic action. No generic “safe” flag substitutes for declared hazard coverage. |
| P0 | A durable run/replay package | One manifest identifies workflow/source, scene, controller, model, uncertainty contract, source hashes, resources and observations. A collaborator can inspect the completed experiment without the original inference process or mutable live files. Replay is explicitly distinct from launching a new experiment. |
| P1 | A reusable scientific task contract | Domain-specific preparation and measurement providers connect through explicit inputs, units, jobs, resources, sample lineage and refusal semantics. A second task reuses orchestration and scoring infrastructure without modifying its controller to insert a solution. |
| P1 | Physical and numerical scope made legible | The operator can distinguish rigid transport, separate deformable assay, empirical source replay and synthetic response. Numerical controls remain fixed; failed refinement/isolation tests remain visible. A realistic picture is not evidence of validated constitutive behavior. |

A successful demonstration can satisfy these bounded gates without claiming a
new material or biological discovery. To claim that rehearsal improves agents,
run the predeclared matched direct/additional-reasoning/rehearsal comparison with
independent cases and comparable inference/tool budgets. A single successful
revision establishes an example, not a population-level improvement.

## Research grounding and differentiation

The materials question has a credible physical precedent. The BEAR study couples
additive manufacturing, robotic handling, weighing and compression to investigate
energy absorption. Our selected workflow is inspired by that experimental loop;
bounded synthetic elastic assays do not reproduce its full material response or
its discovered designs.
[BEAR, Nature Communications](https://www.nature.com/articles/s41467-024-48534-4)

ExMech additionally demonstrates a design/manufacture/characterize/learn platform
with post-processing, weighing, compression and shear. Its discussion of
simulation/experiment differences supports explicit fidelity boundaries here.
Adding an automatic printer animation or more stations would not reproduce that
closed loop. [ExMech, Nature Communications](https://www.nature.com/articles/s41467-026-70675-x)

For biology, SAMPLE is a useful example of automated gene assembly, cell-free
expression, biochemical characterization and exception handling. It motivates
sample/control lineage and independent preparations. Our finite optical rereads
must not be presented as new preparations, independent biological replication or
a validated mechanistic protein model.
[SAMPLE, Nature Chemical Engineering](https://www.nature.com/articles/s44286-023-00002-4)

AgentBoard motivates intermediate progress and interactive trajectory inspection.
Its lesson here is to expose meaningful experimental subgoals and reversals,
rather than use software-test counts as a substitute for agent capability.
[AgentBoard, NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/877b40688e330a0e2a3fc24084208dfa-Abstract-Datasets_and_Benchmarks_Track.html)

SafeLab already studies embodied laboratory safety throughout trajectories and
reports a distinction between task success and safe success. Laboratory assets,
RL support and a safety dashboard are therefore related work, not our novelty.
Our defensible distinction is experimental validity and agent-selected diagnostic
rehearsal connected to actual physical evidence. Current contact monitors cover
declared contacts, not every laboratory hazard.
[SafeLab, ICML 2026](https://proceedings.mlr.press/v306/bai26e.html)

There is also substantial recent overlap with the broad platform framing:

| Related work | What it already covers | Our useful additional question |
|---|---|---|
| [SciGym](https://arxiv.org/abs/2507.02083) | Iterative experimental design and analysis using curated systems-biology models | Does physically unreliable execution corrupt an otherwise reasonable scientific experiment? |
| [SciHorizon-eLab](https://arxiv.org/abs/2609.30971) | Protocol-to-embodied-task compilation, generated success specifications and step-level evaluation | Can independent experimental-validity evidence drive a scientific agent's diagnostic revision? |
| [ChemWorld](https://arxiv.org/abs/2608.10792) | Typed public/private experimental worlds, resource/failure records, replay and controlled hidden-law variations | What changes when measurements depend on actual robot contact, support and instrument loading? |
| [Robotic chemistry stress test](https://arxiv.org/abs/2607.23045) | Physically constrained workflow executability and evidence-driven replanning in a real laboratory | Can inexpensive rehearsal expose a consequential failure before committing the separate execution budget? |

These are positioning comparisons from primary paper records and official
project material, not reproduced benchmark comparisons. We should not claim to
be the first configurable laboratory simulator, first replayable scientific
environment, or first trajectory-level laboratory benchmark.

## NVIDIA integration that adds scientific value

| Integration | Useful role | Required closure evidence |
|---|---|---|
| Isaac Lab / Arena | A reusable scientific task with interchangeable policies, actions, observations, rewards and episode boundaries | Actual upstream manager/action/observation interfaces execute and reset; task outcomes agree with the independent scientific verifier. State clearly which integration is an external bridge and which is native. |
| Batched full laboratories | Controlled robustness studies across layouts and handling variations | Independent world identity, no cross-world coupling, complete own-world reset and custody, measured wall time/memory/steps, and separate per-world outcomes. Parallel scenes do not imply independent scientific reasoning. |
| Warp / Newton physical process | A consequential sensor/measurement response under explicit constitutive assumptions | Numerical isolation, timestep/packing refinement and material-response controls pass before integration; native jobs bind their actual inputs and outputs. Empirical agreement requires separate experimental data. |
| Cosmos | A visual diagnostic tool operating on actual own-world images/video | Frozen image-only cases, actual image payloads, image-grounded diagnosis scored against independent simulator evidence, and a physically executed successful recovery. Textual answers or camera-conditioned calls alone are insufficient. |

NVIDIA describes Arena as modular GPU-accelerated policy evaluation. Aligning a
scientific task and its verifier with that interface is useful; merely invoking a
stock runner is a narrower integration.
[Isaac Lab-Arena](https://developer.nvidia.com/isaac/lab-arena)

Cosmos supports physical reasoning and generation. Generated future images may
be a hypothesis or model prediction; they must never replace authoritative
simulator sensor/contact evidence in our scoring.
[Cosmos runtime documentation](https://docs.nvidia.com/cosmos/latest/cosmos3/index.html)

NVIDIA/Thermo Fisher describe orchestration, instrument integration and quality
control as autonomous-lab directions. This establishes relevant context, not
evidence that our implementation transfers to their instruments or will satisfy
hackathon judges.
[NVIDIA autonomous-lab announcement](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-BioNeMo-Platform-Adopted-by-Life-Sciences-Leaders-to-Accelerate-AI-Driven-Drug-Discovery/default.aspx)

## Read-only code review findings

Reviewed `labenv/quantized_cpu_inference.py`,
`labenv/native_program_campaign_audit.py`, and
`scripts/run_native_quantized_program_campaign.py`, plus their immediate
contracts and tests. The physical campaign sources were frozen; this reviewer
did not change them or interrupt any process. Findings were sent to the primary
developer while the jobs were running. Their repair/qualification status belongs
in the subsequent independent report; this document describes the observed code.

1. **P0: subordinate qualification flags can survive a failed overall audit.**
   `link_phases()` may set `fresh_rehearsals_qualified` and
   `final_transfer_qualified` true while another source, owner or wire check fails.
   The native campaign audit overrides overall integrity and scientific success,
   but originally retained these two values through `**linked`. Mask every
   qualification flag by the final complete-audit result. Mutation acceptance:
   start with valid cross-phase evidence, corrupt one independent source/owner
   binding, and require every qualification flag to be false. The earlier
   `program_campaign_audit.audit()` already uses this masking pattern.

2. **P1: independently reconstruct initial-program and reservation relationships.**
   The production runner verifies the initial author before inference. The
   terminal native auditor originally did not rerun `author_bound()` or compare
   `agent.initial_program` with the frozen verified author's `program.json`.
   Similarly, it validated the reservation and froze each case bank without
   explicitly comparing the bank's contents to the corresponding reservation
   cases. Causal replay verifies the recorded controller; it does not alone prove
   these separate lineage links. Add exact comparisons and mutation cases.

3. **P1: strengthen terminal-owner attribution and derived summaries.**
   Original native checks bind PIDs but omit the older auditor's exact output
   directory/argv relationship and some available start-tick relationships.
   Require the exact campaign command, available launch/owner generations, and
   integer start ticks. Also compare declared `model_calls`,
   `rehearsals_requested` and `program_changed` with independently reconstructed
   values. Correct recomputed costs should not coexist with accepted contradictory
   producer counters.

4. **P2: transient file-descriptor disappearance can abort a healthy inference.**
   `NativeCPUModel.identity()` enumerates `/proc/PID/fd` then reads every symlink.
   A concurrent C++ HTTP worker can close a transient descriptor between those
   operations. Handle that specific disappearance while still requiring the
   pinned live process and a matching owned listening-socket inode. Do not catch
   every process/permission error or weaken endpoint attribution. This is a
   reliability risk, not an observed campaign failure.

The code appropriately keeps actual model requests/replies, exact tool selection,
fresh physical records and final held-out execution separate. It does not insert
a replacement graph after a model failure or infer comparative benefit from one
successful transfer. Retain those boundaries through the package's UI and any
future adapters.

Review follow-up: the primary developer reported retiring only the frozen CPU
auditor, preserving its interruption, and freezing a replacement review after
repairing findings 1–3. The inference-descriptor change remains deferred while
the actual model campaign uses its frozen source. A further budget-consistency
check remains a follow-up: independently bind the agent's decision/rehearsal/
proposal limits to campaign admission, not just to its own replayed report. These
reported repairs are not an independent completed-campaign qualification.

## Numerical MPM review: the next discriminating tests

This review read the retained GS refinement evidence, captured Newton sources
and installed Warp point-basis implementation. It changed no solver code, limits
or running job. Owner 047's 5,000-iteration matrix is already frozen; preserve it
as the direct test of whether the prior iteration budget explains the failures.

The retained 1,000-iteration matrix failed three original checks: the refined
duplicate elastic peak-force comparison and both refined loading-work
comparisons. Actual elastic loading work rose from 0.020903 J to 0.027267 J;
plastic loading work rose from 0.005722 J to 0.007083 J. Refined duplicate peaks
were 7.32747 N and 7.15472 N, outside the original 2% limit.

The earlier GS-neighbor trace reports residuals outside 1e-7 on 956 of 960
steps, including 116 of 120 precontact settling steps and every later interval.
Its maximum infinity norm is approximately 0.001295. This supports testing
underconvergence; it does not establish the cause of the full-matrix differences.
The SDK graph loop initializes its iteration counter to one and adds five after
five sweeps. Its reported 1,001 means 1,000 actual sweeps, and 5,001 means 5,000;
do not describe the reporting offset as an extra solver iteration.

There is a second concrete hypothesis: **the `pic8` contact-basis cap can be
exceeded during compression**. Captured Newton `_make_pic_basis_space()` passes
the numeric suffix as `max_nodes_per_element`. Installed Warp
`UnstructuredPointTopology._make_element_node_count()` takes the minimum of that
cap and the quadrature point count. Two initial particles per grid-cell axis
produce eight particles, but compression and cell crossings can put more than
eight in a cell.

A CPU-only census of the saved particle positions, using
`floor(position / voxel_size)`, finds a maximum of 12 particles per cell in the
loaded snapshots. Baseline elastic world 0 at step 360 has 72 cells above eight;
the refined counterpart has 292. About 10.7% and 11.8% of parcels respectively
exceed an eight-per-cell count in that approximate census. Exact native cell
indices, quadrature counts and contact-basis participation were not captured by
that calculation. It is evidence for a targeted diagnostic, not proof that
those percentages of physical contacts were dropped or a confirmed root cause.

| Order | Focused test | What it distinguishes |
|---|---|---|
| 1 | Finish the frozen 5,000-iteration matrix with actual residual traces and unchanged response limits | Whether more sweeps reduce residuals and fix response/refinement failures together |
| 2 | Capture exact native quadrature cell occupancy and number of represented contact-basis nodes through loading | Whether `pic8` truncation is actually active; approximate floor-bin counts alone cannot establish it |
| 3 | Compare the same duplicate elastic case with `pic8` and uncapped `pic` or sufficient `pic27`, same solver budget and all original limits | Contact-basis truncation/order sensitivity versus solver-only underconvergence |
| 4 | If the cap test is promising, run the original complete baseline/half-timestep/refinement matrix under the separately declared new discretization | Full response qualification after a contact discretization change; no retrospective substitution for attempt 042/047 |
| 5 | Separate particle refinement at fixed grid spacing from grid refinement at controlled particle density | The current refinement changes particle pitch and voxel spacing together, so it cannot attribute their individual effects |
| 6 | Hold local geometry fixed and compare coincident independent worlds, grid-aligned translations and fractional-cell shifts | Legitimate grid-phase sensitivity versus finite-iteration ordering or world-isolation defects |

Do not first tune yield stress, damping, friction or the numerical limits to
make an authored example pass. The current material assignments are useful
controls. The separately captured operator test already rules out some simple
off-world matrix blocks; it does not rule out contact discretization, shared
iteration stopping, numerical ordering or all transient state coupling.

Bulk inertia is not the leading explanation from the retained trace: maximum
total elastic loading kinetic energy is about 4.55e-7 J against 0.0273 J of
loading work in the refined case. Local maximum velocities are larger and still
need inspection. Refined elastic net platen work is about 0.00649 J, versus
0.000811 J at baseline. This signed loop work includes numerical effects and
does not establish plastic dissipation in a nominally elastic control.

Record resolved defaults as well as requested options. `integration_scheme=pic`
controls shape-function support; it does **not** select PIC particle/grid
transfer. The pinned SDK's default `transfer_scheme` is APIC. Collider velocity
mode, transfer scheme and contact-basis capacity should appear in future result
manifests. This is a reproducibility improvement, not a reason to change the
frozen experiment. [Newton solver documentation](https://newton-physics.github.io/newton/latest/api/_generated/newton.solvers.SolverImplicitMPM.html)

The current response auditor does not make the newly captured iteration
residuals an acceptance gate. Report residual convergence separately even if
the original bounded response controls pass. Neither kind of numerical result
qualifies native-room coupling, empirical plasticity, fracture, fluidics or
soft-body manipulation.

Follow-up actual result: the separately implemented CPU reconstruction has now
examined all eight archived states for both particle packings using actual native
quadrature, contact restrictions and collider rasterization. Its **210 checks
passed**. `pic8` omissions are real, but **zero omitted particles were native
contact candidates at any sampled state**. The direct contact-loss explanation
is therefore not supported by those observations. Preserve that negative result.
The separately frozen owner 051 tests complete duplicate elastic cycles with
`pic8` versus uncapped `pic` after owner 047; no force loss or fix is inferred.
See [the capacity diagnostic and reproduction guide](mpm-contact-capacity.md).

## What a collaborator should be able to answer immediately

- What scientific question was attempted, and which published workflow inspired it?
- What did the model actually choose, what did the robot physically do, and what
  was refused?
- Which observation justified accepting or rejecting the measurement?
- What changed after rehearsal, and which claim remains unproven?
- Is this live execution, exact recorded replay, a configured scene or generated
  prediction?
- Can I run a qualified preset, inspect its manifest, and add a provider/task
  without editing a hidden recovery script?

These answers, with clickable original evidence, are the persuasive package.
Visual scale and polish should make those answers easier to see.
