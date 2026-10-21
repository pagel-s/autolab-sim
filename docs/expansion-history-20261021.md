# Historical development log — through 21 October 2026

Archived verbatim from the former tracker. Statements such as “current”, “queued”,
and “executing” describe their original milestones, not present process status.
For current scope and acceptance, see [the overall tracker](expansion-status.md).

## Verified outcome update — 2026-10-21

Four of five stretch integration gates passed: mobile consequential reweighing,
parallel diagnostic isolation, independent public-API controllers, and fresh
physical biology preparations with explicitly simulated endpoint observations.
Native visual recovery **did not pass**. Attempt 001 accepted a biased mass;
attempt 002 selected inspection then repair but failed a strict response parser;
attempt 003 with repaired parser accepted the biased mass. Failed attempts are
retained. No successful Cosmos recovery or general visual competence is claimed.

The expanded readiness audit therefore has an open stretch gate. The earlier
29/29 milestone is historical, not current all-stretch completion. Native GPU
batching, broader room/perception generality and validated biology process models
also remain beyond these bounded qualifications.

# Full research expansion — execution tracker

Updated 2026-10-21. User authorized all remaining work, including the larger
mobile and scientific-process extensions. This is the maintained work tracker;
the native goal remains an older usage-limited instrument-library goal and its
API cannot edit that objective. Do not mark it complete to bypass that limit.

## Active stretch closure — 2026-10-21

The current authorized sequence is mobile scientific diagnosis/reweighing,
parallel diagnostic laboratories, useful native visual diagnosis, and fresh
biology repeats. Implementation and physical qualification are in progress;
new acceptance is determined by the run artifacts, not by code presence.

- `mobile-diagnostic-001`: physical split-support weighing, contact inspection,
  driven support withdrawal, invalidation of old jobs, fresh mass and assay,
  followed by archive delivery. **Passed**, including independent evidence audit.
  Contact mass changed from 7.529 g to 8.000 g, correcting a 6.26% specific-energy
  overestimate in the authored elastic assay.
- The parallel coordinator can now require diagnostic-specific standalone
  evidence and audit diagnostic recovery in each child world. Diagnostic batch
  qualification **passed** as `parallel-diagnostic-facilities-001`: 524.97 s
  elapsed, 492.66 s process overlap, 5,367 MiB peak GPU memory.
  `parallel-controlled-facilities-001` additionally qualifies separate public-API
  controller processes. This remains process parallelism, not native batching.
- `mobile-visual-diagnostic-001`: native Cosmos accepted the biased measurement
  without inspection; physical workflow completed but scientific qualification
  failed. `mobile-visual-diagnostic-002` is queued with disclosed native reasoning
  and a larger token budget. It chose inspection and repair, but its redundant
  action field was rejected by the parser before repair executed. Attempt 003
  preserves the explicit numeric choice and checks any auxiliary action name for
  agreement. The failed attempts remain preserved; no forced repair or fallback.
- `biology-fresh-repeats-001`: failed at the runtime provenance boundary after
  the source-plate workflow. Explicit `simulated_repeat` provenance and public
  preparation identities are now implemented and tested.
  `biology-fresh-repeats-002` **passed** the source plate followed by two
  new prepared-plate episodes, each with physical handling/contact checks. Fresh endpoint draws are explicitly labelled an
  **unvalidated stochastic surrogate**, conditioned on source triplicate moments;
  no new empirical observation, kinetic-model or biological validation claim.
- Software regression now passes 205 tests, including stale measurement
  invalidation, independent preparation identities, stable rereads and model
  decision dispatch. Physical acceptance remains separate.

## Active priority: environment development first

User direction: agent comparisons are secondary beyond validation. Do not queue
another comparative study as the default next action. Develop the environment,
features, integration infrastructure and stretch capabilities.

Completed development increment: configurable physical workstation networks in
the mobile runner. Two separate workstations now support same-world physical
pickup, arm retraction, stabilizer retraction, reverse undocking, wheel-driven
specimen transport, docking, verified deposit and scientific measurement.

- `physical-facility-transfer-001`: 2.001 m measured specimen travel, 4.30 mm
  deposit error, 4.83 mm settled docking error, valid contact mass and elastic assay.
- `physical-facility-transfer-002`: changed station spacing; 2.501 m measured
  travel, 2.81 mm deposit error, 4.88 mm docking error, valid measurement/assay.
- Both successful routes had zero detected workstation obstacle contact. Physical
  finger grasp is maintained in transit; no specimen teleport or grasp weld.
- `physical-facility-blocked-001`: an added workbench obstructed the route and
  triggered contact termination. This validates detection, **not avoidance or
  replanning**. The failed run is retained as expected negative evidence.
- 157 software tests pass. Aggregate evidence is
  `reports/physical-facility-development-001/qualification.json`.

The generic facility scheduler is now connected to the bounded physical
three-station workflow. Larger declared room layouts still need their own
physical routes and qualification. Control uses exact odometry/IK, not
perception-based autonomy.

Current development increment: a continuous preparation → measurement → archive
route, with physical re-grasp after measurement, separate contact pads and
sequential custody validation. `physical-facility-archive-001` is the new real
Isaac qualification; both its final report and handoff audit passed. Two physical
transfers completed; archive deposit error was 2.18 mm and detected workstation
contact was zero. Final dock yaw error was 0.985° against a 1° limit, so robustness
across more layouts remains unproven.
The software regression passes 166 tests; evidence is in
`reports/physical-facility-archive-software-001/`.

Current development acceptance: scheduler dispatch and physical dock recovery
passed; declared-obstacle detour passed. Two complete process-isolated labs passed
concurrent qualification. Online obstacle perception/replanning remains open.
Demo development acceptance, in order:
1. Dispatch the physical primitives from the existing facility scheduler, with
   live custody updates and explicit secured-grasp transport (not fictional tray
   support). A failed physical operation must leave the logical task incomplete.
2. Add an obstruction-and-recovery case: stop before contact, select a feasible
   alternate route, and finish the same instrument job without resetting custody.
3. Connect a consequential weighing diagnostic to this continuous workflow so
   the agent can challenge a measurement and physically remeasure the specimen.
4. Replicate the complete qualified workflow into isolated worlds, checking
   sample/contact/job isolation and measuring actual throughput.

No additional agent comparison is queued by default. Commands and limits:
[physical facility guide](physical-facility.md).

## Scheduler and recovery development — current validation

Implemented live `Facility` dispatch into physical pick, secured-grasp transport,
dock and deposit callbacks. Live instrument observations are captured at job
completion before handling unlocks. Configurations naming physical providers
cannot silently use the replay provider. A read-only physical-facility observer
shows camera frames, requested actions, committed sample custody and jobs at
`http://127.0.0.1:8785/?view=facility`.

- `physical-scheduler-001`: failed at archive dock tolerance. The scheduler
  correctly withheld release. Its original refine callback only rechecked pose;
  this has been replaced with physical feet retraction, wheel correction and
  redeployment, targeting 3 mm / 0.35 degrees before the unchanged 5 mm / 1 degree
  acceptance check. Failed evidence is retained.
- `physical-scheduler-detour-001`: explicitly interrupted to repair that issue;
  partial frames are not qualification evidence.
- `physical-scheduler-002`: passed physical, scheduler and handoff audit. Archive
  yaw initially failed at 1.012 degrees; actual wheel correction reduced it to
  0.320 degrees. Final dock error 2.61 mm; archive deposit error 2.80 mm.
- `physical-scheduler-detour-002`: passed the complete obstructed-aisle workflow
  and handoff audit, with zero detected obstacle contact. Archive deposit error
  2.53 mm; final dock error 4.90 mm. These remain single-run qualifications.
- Declared-obstacle transit planning is implemented with a conservative 0.65 m
  footprint inflation and route-to-scheduler binding. It is not perception or
  online recovery from an unexpected obstacle. Detour physics is qualified for
  this declared layout.

`physical-api-001` passed actual control through a separate HTTP client: 27
commands, no direct simulator access, no logical-only reset, and exact agreement
between the client transcript and physical scheduler actions. The observer is
read-only; an agent interacts through `/observe`, `/actions`, and `/step` on the
loopback service. Startup instructions are in `docs/physical-facility.md`.
All 188 software tests pass. The combined bounded integration audit passes
20/20 checks in `reports/physical-facility-integration-001/qualification.json`.
The expanded strict readiness audit now passes **29/29 local gates**; the earlier
24-gate milestone below is retained as history.

The broad stretch objective is **not complete**. Two complete laboratories passed
concurrent qualification in `reports/parallel-facilities-001/`: 537.01 s total,
494.59 s overlap, 5,459 MiB peak total GPU use, both physical/scheduler/handoff
audits passed. This uses separate Isaac processes, not native GPU world batching. Consequential diagnostic
reweighing within this mobile workflow, useful evaluated
Cosmos diagnosis, and fresh independent biology repeats remain open. Existing
bounded Warp/Arena/Cosmos component evidence must not be relabeled as full-lab
integration of these capabilities.

## Current milestone: local integrated platform qualified

Completed 2026-10-21 at 05:58:58 UTC. The strict local readiness audit passes
**24/24 local gates**. Second-machine reproduction remains deferred. This closes
the bounded local integration/validation milestone, **not the broader ambition of
an extensible, room-scale autonomous scientific laboratory**.

The final twelve-case study on repaired source completed with no fatal physical
motion errors and no unintended contacts:

| Condition | Operational completion | Scientifically valid |
|---|---:|---:|
| Direct execution | 2/4 | 1/4 |
| Extra reasoning | 4/4 | 2/4 |
| GPU rehearsal | 4/4 | 2/4 |

Independent audit: five scientifically valid episodes, five completed episodes
accepting biased masses, two agent early stops. Rehearsal corrected the second
specimen in one shared-support episode but left the first biased. No advantage
over extra reasoning is demonstrated; four authored development cases per
condition do not establish statistical generalization.

Evidence: `reports/expansion/final-controller-20261021-v2/` and
`reports/expansion/final-setup-20261021-v2/`. The owned model stopped with code 0.
151 regression tests passed. The previous studies and failed engineering attempts
remain preserved, not overwritten by these results.

### Environment, features and stretch goals: what remains open

The next work is not simply more agent comparisons. Keep these distinct from the
bounded integration gates above:

| Goal | Current implementation | Open development/validation |
|---|---|---|
| Flexible laboratory configurations | Workflow dependencies, capabilities, device/sample state, layouts and measurement-provider contracts; larger facility scheduler/API | Qualify new layouts; physically connect the larger facility rooms to the mobile scientific workflow |
| Room-scale autonomy | Three-station scheduler-driven execution, physical docking correction and declared-obstacle detour qualified | Online perception/replanning, general room layouts and robustness across more placements |
| Embodied-control extension | Physical arm skills, contact checks, exact-state IK controller and bounded endpoint recovery | General manipulation or learned policies; arbitrary geometry and layout generalization |
| Parallel whole laboratories | Two complete process-isolated mobile lab workflows passed concurrently: nominal and obstructed aisle; measured throughput and VRAM. Separately, native Arena tasks at 16 worlds and 16 arm trajectories | Native GPU-batched complete labs, broader scale/layout qualification, per-world agent orchestration |
| Rich process simulation | Numerically verified Warp axial elasticity coupled to physical instrument loading | Validated nonlinear/deformable models, fracture or fluidics; these are not currently implemented capabilities |
| Biology experimental closure | Source plate plus two physically executed fresh prepared-plate repeats; distinct stochastic endpoint observations and preparation-level analysis | Validate the endpoint surrogate; general agent-selected repeat campaigns, preparation/liquid handling and kinetics |
| Autonomous experimental selection | Existing sourced campaign interfaces and agent scientific decisions | Rehearsal-conditioned adaptive campaigns with budgeted selection, uncertainty, controls and held-out evaluation |
| Visual scientific diagnosis | Native Cosmos camera/action loop with verified inputs and source provenance | Demonstrate useful diagnosis/recovery against independent evidence; current task failures are retained |
| Scientific decision flexibility | Fixed-arm and mobile contact inspection/intervention/fresh reweigh, with old dependent jobs invalidated | Late abstention, reopening archived samples and revising completed experimental plans |
| Generalization and portability | Reproducible local commands, frozen sources, independent audits | New workflows/held-out cases, repetitions and second-machine reproduction |

These remain open goals, not silently covered by “integration passed.” Do not
claim a general-purpose digital twin, learned laboratory robot, experimental
material validation or a new scientific discovery from the current evidence.

| Work package | Current evidence / remaining acceptance |
|---|---|
| Core full-cell operation | Real LLM success on a nominal case; independent scripted support diagnosis/recovery passed. Earlier robot skill failures remain retained; the final twelve-case controller audit has no fatal motion errors. |
| Comparative science | Complete non-thinking 14B study: 1/4 scientifically valid in each of direct, extra reasoning and rehearsal. No benefit established. Thinking study completed through explicit continuation: direct 1/4, extra reasoning 2/4, rehearsal 1/4 scientifically valid. No rehearsal advantage established. Original interrupted attempt remains retained. |
| Whole-workflow rehearsal | Four agent-selected full physical reference rollouts completed in separate worlds. Independent final LLM execution ran but stopped before completing archival; integration works, successful scientific transfer is not established. |
| Mobile science | Both scripted and real 14B LLM runs passed navigation, docking, contact grasp/deposit, weighing and elastic assay within the same world. Authored workstation, exact odometry and privileged IK; not general room navigation. |
| Elastic device integration | `full-cell-elastic-reference-006` passed both physical specimen workflows on the final controller with independent numerical scoring and zero unintended contacts. Attempts 001, 003 and 004 are retained failures. Authored event-level small-strain solver, no fracture/deforming robot-contact claim. |
| Native Arena | Independent commands/reset isolation passed at 16 worlds. Standard native policy runner passed 32 episodes across 16 worlds with scientific success rate 1.0 using a transparent sensor-based reference policy. High-level instrument actions, not robot motor policy training. |
| Parallel robotics | Sixteen physical arms passed bounded joint trajectories. Parallel complete sample-handling laboratories are not established. |
| Cosmos | Native instrument-only and camera-conditioned full-cell loops both executed. Final camera rerun 003 passed input/provenance audit (14 image-bearing calls, 11 distinct raw frames). Models stopped after one of two specimens; operational and scientific scores are false. Do not equate working inference integration with task success or visual reasoning benefit. |
| Biology | Thinking 14B completed physical work and selected the correct top candidate but omitted required repeat requests; scientific score false. New independent repeats are not physically executed by this benchmark. |
| Operator readiness | Launcher startup/execution/save/shutdown passed: 34 LLM calls, valid scientific result, zero unintended contacts, owned service exited with code 0. GPU ownership checks hardened. 151 regression tests passed after endpoint-servo hardening. |
| Reproduction | Second-machine execution is explicitly deferred by user. Local continuation retains every failed/interrupted attempt. |
| Presentation | No new video or paper figure work. Tomorrow's parallel-lab figure concept is recorded below only. |

## Latest user priority — runnable setup for 21 October

Presentation video and figure production are deferred. Existing drafts are historical working artifacts; do not spend further validation time polishing them. Preserve raw simulator evidence needed to inspect experiments.

Acceptance target: reproducible development and experimental commands, all stretch features tested, and an end-to-end full-lab integration run. Component checks alone do not qualify an integrated stretch feature. Explicitly retain open integration gates for mobile manipulation plus scientific measurement, full-robot rehearsal, active perception, per-world Arena agents, and coupling the numerical process provider to laboratory actions. Same-world mobile science, full-cell process coupling, whole-workflow rehearsal and native Arena now have runtime evidence. Their scope and agent failures are stated in the current table above; queue v5 is retained as interrupted history.

Figure concept for tomorrow (record only; do not build now): many parallel laboratory visualizations with slightly different configurations, experimental layouts and expert/agent setups, accompanied by result panels. Aim for a visually striking comparison grounded in actual recorded configurations and outcomes.

## Execute the queued work

`run_expansion_batch.py` owns the GPU sequentially: mobile qualification, a biology
run, then twelve materials runs with independent planning processes. Inspect its
`reports/expansion/<batch>/status.json` and per-job logs. It retains failed jobs and
continues independent cases. Agent failures are outcomes, not successful benchmark
results. Never change the frozen spec while its batch runs.

The public planning record excludes private GPU force audits and final-world
parameters. Rehearsal geometry/distribution is authored development data. An
execution brief is model output and can be wrong: it is not a recovery controller.
The current planner's interpretation of small force fluctuations is questionable;
retain it and evaluate the resulting actions rather than rewriting its answer.

A scripted full-cell support-recovery positive control reached final archival placement but failed physical placement verification (`reference-cell-support-001`). Its video/error are retained. The revised reference policy, with one explicit recorded re-pick/place retry, passed in `reference-cell-support-002`: physical completion, both masses within 0.00002% of ground truth, correct ranking and zero unintended contacts. This is a deterministic engineering positive control, never an LLM fallback.

Evidence-history development attempt 001 hit a relative-output-path report bug after repeated weighing actions; it is an infrastructure failure, not another completed comparison. The runner now resolves output paths before writing video references. Clean rerun `full-cell-history-development-002` completed and saved correctly: 64 calls exhausted in repeated weighing, with physical and scientific completion both false. Evidence history alone did not resolve the loop.

The larger local-model experiment is being prepared with pinned Qwen3-14B weights and isolated NF4 inference. The remote transport now supports both planning and execution. The checkpoint is downloaded and its local endpoint has passed actual constrained inference. Coexistence with one Isaac app measured 13,150 MiB total GPU use. The frozen comparison completed all 12 cases: each condition achieved 3/4 operational completions and 1/4 scientifically valid completions. Four agent-selected GPU diagnostic batches ran. Shared-support episodes accepted biased masses; three clear-case episodes failed motion checks. No rehearsal advantage was demonstrated. Biology selected the correct top candidate but omitted required repeat requests, so its scientific score failed. A separately specified bounded-thinking follow-up is queued after the non-thinking batch and LLM mobile run.

Mobile mount diagnosis: the single-articulation design in attempts 009/010 eliminates measured relative rotation and keeps mount translation error below 0.1 µm. Those initial attempts failed a 24 mm TCP tracking check. Subsequent servo qualification 015 passed the docked transfer; full-route qualification 019 subsequently passed.

Software validation: 137 regression tests passed with localhost sockets enabled. A subsequent targeted test also passed for the mobile scientific-score edge case: physical failure cannot retain a scientific-success label. The new launcher’s GPU-ownership guard was exercised against the actual running queue and correctly refused to start another experiment. Physical stretch acceptance is still determined by the queued run artifacts, not these software checks.


## 2026-10-21 final local hardening

The full thinking comparison is now complete in `reports/expansion/local-completion-20261021-v1/combined-comparison.json`. Its descriptive failure audit separates early stopping, biased/stale measurements and a physical motion failure. The constrained terminal materials menu requires a ranking; these runs do not establish late abstention or reopening archived specimens.

All original local integration gates passed, including the actual one-command launcher and clean owned-model shutdown. Two additional hardening gates are explicit rather than silently ignored:

- `reports/motion-recovery-20261021/status.json`: original blocked-pickup replay plus three station-local candidate replays. Candidate code is not yet applied to the main controller. The opt-in selector has four CPU tests, including preserving configured transit when the robot is elsewhere. After qualification, an applied-controller replay must pass before this gate closes.
- Cosmos adapter provenance previously relied on a wrapper `finally` that native simulator shutdown can bypass. The adapter now persists before inference; an abrupt-exit subprocess test passes. A real camera-mode rerun must write `reports/runs/cosmos-provenance-qualification-002/visual-adapter.json` before this gate closes. Original image inputs were independently hash-audited and the original adapter reconstructed against its pre-run queue hash.

`python3 scripts/check_lab_readiness.py --local --strict` checks the accepted local scope while retaining second-machine reproduction as visibly deferred. No paper figure or edited video is being produced.


## Applied controller and final-source validation

All three station-local candidate replays passed (maximum tracking error about 3.1 mm). The original route independently reproduced the 0.1591 m blocked motion. Production now opts only the compression station into direct pickup from its already-reached retreat position; other positions keep their configured transit.

`motion-recovery-applied-001` fixed the pickup but rejected an approximately 12 mm archive placement error. The retained follow-up `motion-recovery-applied-002` completed with one explicit reference-policy re-pick/place retry, maximum tracking error 3.33 mm, zero unintended contacts and the guarded route actually exercised. This retry is not injected into LLM execution.

148 regression tests passed on the repaired source. The final worker `reports/expansion/final-setup-20261021-v2/status.json` now freezes the implementation and runs:
1. Real native Cosmos camera execution, verifying provenance survives native shutdown.
2. Both physical elastic-instrument jobs on the repaired controller.
3. A fresh full twelve-case thinking-agent comparison, `final-controller-20261021-v2`, and its independent failure audit.

Earlier comparison counts describe earlier controller versions; they are not substituted for the final-source study. These final checks subsequently qualified in worker v2; see the current milestone above. No new presentation media are in this queue.


## Endpoint-servo hardening and final validation v2

Final worker v1 stopped correctly before the agent comparison: elastic attempt
003 rejected a 3.35 mm balance placement, then its retry failed a 15.3 mm retreat
tracking check. Diagnostic attempt 004 reproduced the failure and preserved full
physics evidence. The elastic reference runner now saves evaluator evidence even
on failure; attempt 003 lacks that additional artifact and is not rewritten.

The controller now sends the exact endpoint to IK after the interpolation when
needed, bounded to three correction/settle attempts. It still drives the actual
joint motors and retains the 8 mm failure limit and all contact checks. Three new
tests cover convergence, persistent failure and no-op correction; all 151 tests
passed. Elastic attempt 005 then completed both specimens, with scientific and
operational success, zero unintended contacts and no placement retry.

Worker v2 freezes this source and rechecks native Cosmos, the original pickup
regression, elastic coupling (006), and all twelve final thinking comparisons.
Its actual outcomes, not the successful component alone, decide local readiness.
Earlier v1 and elastic attempts 003/004 remain failed evidence.

Final v2 prerequisites completed: native Cosmos provenance, pickup regression 003 (no retry, maximum tracking error 3.14 mm, zero unintended contacts), and elastic coupling 006 (both specimens scientifically valid, zero unintended contacts). The twelve-case final controller comparison is now executing.

## Superseded observer-development notes

## Development in progress — 21 October 2026

The visual diagnostic interface supports three fixed named camera views with
per-image hashes, recorded public requests and the model's actual selected action.
Attempt 004 reached the physical diagnostic but failed response formatting;
attempt 005 completed the scheduler workflow but accepted a biased 7.529 g mass,
so scientific qualification failed. Both are retained. Attempt 006 used
disclosed constrained-choice decoding, uniform render illumination and a repeated
post-image action menu. It again accepted the biased mass; scheduler completion
was true, scientific validity was false, and qualification failed. All three
image hashes matched the native service input log. Its owned services stopped.
No successful visual recovery is claimed.

The [browser-reviewed observer increment](../reports/hackathon-observer-review-20261021/qualification.json) now separates scheduler workflow completion from scientific validity,
shows measured mass lineage, current recorded workflow milestones and explicitly
scoped navigation-contact evidence,
and displays diagnostic cameras even when inference fails. Browser checks verified
the reference recovery (7.529 g → 8.000 g), the completed-but-invalid attempt 005,
and loading of all three captured diagnostic views. The milestone strip can show
4/4 completed beside an invalid scientific result. General progress curves and
comprehensive trajectory-safety coverage remain frontend/backend development work.

A failure-path evidence fix now preserves measured motion/contact/custody metadata
even when scientific qualification fails; early missing evidence stays absent.
It has CPU regression coverage but has not yet been exercised by a fresh physical
run. Existing failed reports are retained unchanged.

[Frontend demo guideline](frontend-demo-guideline.md) specifies the proposed
interactive control room, parallel laboratory wall, decision/evidence timeline,
scientific consequence panel and required supervisor integrations. It distinguishes
existing observation APIs from proposed launch/control features. The observer
summary increment above is implemented; the complete proposed frontend, supervisor
controls, progress analytics and broader safety instrumentation remain open.


## Superseded native qualification notes

Native batching development is underway. A reusable USD template, native scene,
independent reference command queues, asynchronous GPU instrument microbatches,
reset epochs, source snapshots and a fail-closed audit are implemented. Two worlds
passed actual bilateral contact pickup and 100 mm lifts. A wheel-loading failure
was diagnosed with real wheel/ground forces and corrected through documented
contact clearance. The first complete run then exposed an unstable split-pan
fixture: the assay refused a specimen that tipped off the pan after support
withdrawal. Both failures are retained.

The corrected balance fixture passed in **four native worlds**, including fresh
contact-based mass acquisition and two GPU microbatches with distinct assay loads.
Complete attempt 006 then passed fresh mass and assay in all four worlds but
stopped on a robot/workstation contact during the archive approach. It remains a
failed complete workflow. A heading-first archive approach then passed a
separate four-world pickup/transport/dock/deposit probe with zero monitored
workstation contacts. Complete qualification still requires both
station transfers and an independent-world reset probe. The observer has a native
laboratory wall with actual per-world camera images, commands and measurement
lineage. [Native implementation and commands](native-parallel-labs.md).

The scientific-plan interface now accepts arbitrary bounded command sequences,
including scientifically flawed sequences. It exposes only recorded instrument
observations to the planner, separates operation completion from evaluator
validity, and preserves exact requested commands and job lineage. The real-model
rehearsal/revision pipeline and frozen final fixture variations are implemented;
runtime qualification is in progress. In attempt 001, the supplied protocol
completed all four development fixtures with **0/4 scientifically valid results**.
The real model incorrectly treated constitutive-domain validity as overall
measurement validity and kept the flawed protocol. Its final physical run was
explicitly interrupted to avoid repeating attempt 006's unqualified archive
approach; the decision, physical evidence and operator-abort reason are retained.
Attempt 002 used bounded reasoning and clearer numerical-domain semantics but
again kept the flawed protocol despite acknowledging unverified mass accuracy.
Its separate four-world final execution stopped on a measurement-dock timeout
at 5.304 mm, outside the unchanged 5 mm limit, before final scientific scoring.
Reference attempt 007 was explicitly interrupted when it began repeating that
controller; this is an operator abort, not a completed physical qualification.
The public support diagnostic now adds a comparison of measured balance and
external vertical loads, including the fraction carried outside the balance;
it contains no hidden mass or prescribed recovery. The unused queued attempt 003
was cancelled before launch. A fresh attempt 004 is queued behind qualification
of the new bounded docking correction. It will refuse to run if that physical
gate does not pass for the current navigation source. All prompt/tool changes are separate
development attempts, not matched agent-comparison evidence.
[Scientific rehearsal guide](native-scientific-rehearsal.md).

The native docking controller now corrects lateral alignment at a staging point
and supports bounded retreat/retry for a missed dock. Five navigation software
checks pass, including independent ideal-kinematic convergence/footprint checks.
[Four-world archive probe 002](../reports/native-labs-archive-002/qualification.json)
then passed physical pickup, transport, lateral alignment, docking and deposit
with zero monitored workstation contacts. No retreat was needed in those four
runs; that branch still needs a deliberately perturbed physical qualification.
Position/contact thresholds remain unchanged.
New runs also retain actual sampled base/specimen/TCP trajectories and final
progress, rather than overwriting all intermediate physical positions.

Attempt 004's real model received the measured load comparison and correctly
noticed that roughly 63% of observed support load bypassed the balance, but
still returned the unchanged protocol. It also stated the direction of the
specific-energy bias incorrectly. Its separate full mobile execution is running;
successful agent recovery is still unproven. Complete reference attempt 008 is
queued afterward. The platform exposes these failures rather than repairing the
model's plan behind the scenes.

The [native observer browser review](../reports/native-observer-review-001/qualification.json)
verified four distinct loaded camera images, the actual model decision and
commands, operationally complete but scientifically invalid fixture results,
and an expanded trace that remains open during live polling. This is UI evidence,
separate from physical or scientific qualification.

The nonlinear uniaxial neo-Hookean Warp provider passed **43 independent checks
on CPU and 43 on GPU**. Four contact-loaded native fixtures then passed two
nonlinear GPU microbatches and the independent **17-check coupling audit**. A
replaceable process-provider interface is implemented. This is fixture coupling,
not a robot-delivered nonlinear campaign. The provider remains
a reduced constitutive solve, not a 3D deformable-contact/fracture simulator or an
empirically validated material model. [Provider and evidence](nonlinear-material-provider.md).

Two adaptive materials campaigns completed six sourced-data experiments each,
with explicit budgets, public-only posterior updates, curve analysis and a correct
catalog recommendation. This is reference GP-UCB on recorded data, not an LLM
discovery result or native physical campaign. [Acquisition guide and evidence](adaptive-materials.md).
