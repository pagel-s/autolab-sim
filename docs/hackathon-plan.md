# Hackathon preparation and delivery plan

Recorded 2026-10-20. Baseline implementation: `dbe6659`, branch `feat/three-benchmark-campaigns`.

## Objective

Build and evaluate **“Rehearse before you experiment”**: a configurable scientific laboratory environment in which an LLM proposes an experimental plan, chooses simulation rehearsals, diagnoses threats to measurement validity, revises its execution and makes an evidence-grounded scientific recommendation. Test whether rehearsal improves scientifically valid conclusions compared with direct execution and additional reasoning without rehearsal, under explicit, comparable budgets.

Use a literature-grounded materials workflow as the flagship: compare energy-absorbing structures under a mass constraint, with genuine physical support/contact effects that can invalidate weighing and alter the recommendation. Transfer the same planning/rehearsal interface to a biology workflow with controls, sample provenance and resource constraints. Preserve modular workflow, layout, device, scientific-provider and agent interfaces so additional workflows remain possible. Existing semiconductor work remains reusable infrastructure.

Include the intended extensions: measured GPU-parallel physical rehearsals, a Cosmos visual-diagnosis comparison against independent simulator evidence, and a verified Isaac Lab-Arena adapter. NVIDIA components should serve a measurable scientific or engineering purpose. Do not claim compatibility, throughput, discoveries or performance gains without evidence.

Deliver executable code, reproducible experiments, raw traces, cost and validity metrics, dated milestones, and a compelling demonstration and research summary. Prioritize scientific contribution and meaningful agent behavior over adding equipment or visual polish.

## Expanded execution tracker

The user authorized every remaining item, including mobile manipulation and
scientific-process physics. Follow [current execution status](expansion-status.md)
and the [expanded runbook](expansion-runbook.md) for dated evidence and open gates.

## Physical execution milestone — 2026-10-20

The isolated balance experiment now has a separate, actual fixed-arm cell runner:
`run_full_cell_agent.py`, with recorded Isaac camera video and a human-operated
cell console. The nominal two-specimen materials run completed all operations and
returned the correct source ranking using contact-derived mass. It used explicit
public workflow constraints and constrained action decoding. Failed earlier
harness attempts remain in the run registry. Three materials checks now pass: nominal, an injected placement fault recovered
before weighing, and reversed candidate assignments (which correctly changed the
recommendation to sample-1). The three-plate biology cell also completed its physical workflow after the
transit-route fix, including two placement retries. Its scientific interpretation
remains outside this runner. Qualification and retained controller failures are
documented in [full-cell runs](full-cell-agent-runs.md).

This does **not** close the overall goal. Remaining integration/evaluation gates:

1. Connect agent-chosen rehearsal to the full-cell mission and run a frozen,
   budget-matched direct/extra-reasoning/rehearsal comparison. Current full-cell
   runs are developmental execution checks, without rehearsal.
2. Qualify wider poses, schedules, specimen/plate placements and fault recovery;
   report failure rates rather than treating one successful seed as robustness.
3. Add biology scientific submissions/control-quality decisions to the LLM
   full-cell runner; the existing biology campaign scorer alone is insufficient.
4. Qualify actual mobile manipulation in the larger rooms. Their room renders
   and contract backend are not physical mobile-robot execution.
5. Run Cosmos3 through a compatible authorized runtime. Public checkpoint access
   works; installed Transformers lacks the architecture and Docker access is
   currently denied. Preserve an independent vision baseline and evaluator.
6. Complete and qualify the upstream Arena adapter and any selected scientific
   multiphysics surrogate. Neither is established by a successful Isaac cell run.

## Ambitious extensions and acceptance gates

Agreed 2026-10-20. These are additions/refinements to the research goal, not completed
integrations. They share the same task definitions, observations, actions and
evaluation records. Build the reliable materials loop first, then extend it.

### 1. Autonomous quality-control evaluation — core extension

Make the environment a reproducible testbed for an autonomous lab orchestrator:
protocol → resource allocation → execution → measurement-quality decision →
diagnostic/recovery → scientific conclusion. A device job completing must remain
distinct from its measurement being trustworthy.

Expose a common capability-based device/robot interface, sample and measurement
provenance, observation timestamps and a bounded rehearsal API. The agent may
accept, remeasure, request another observation or defer a conclusion. Quality
decisions must cite observations actually available to it. Keep private physical
truth and final scoring outside this interface.

Acceptance: one literature-grounded materials campaign in which the agent owns
the diagnostic decision, plus a biology transfer using controls and traceable
samples. Report invalid measurements accepted, unnecessary interventions,
scientifically valid conclusions and resource cost. This evaluates orchestration
capabilities; it does not imply an integration with Thermo Fisher hardware.

Basis: NVIDIA's [Thermo Fisher announcement](https://nvidianews.nvidia.com/_gallery/download_pdf/69650cc63d633240fd1f1096/)
describes protocol generation, execution and real-time quality control, with DGX
Spark in its proposed lab orchestration infrastructure. Our proposed contribution
is independently reproducible evaluation before physical deployment. DGX Spark
is not a hardware dependency or a validated target for our implementation.

### 2. Visual diagnosis that changes an experiment — high-value extension

Give a qualified Cosmos model timestamped simulated camera images/video and the
same permitted instrument observations as the comparison vision model. Require
a structured diagnosis, uncertainty/abstention and a proposed diagnostic action.
The scientific agent decides whether and how to act on it.

Use independent contact forces and device/sample state as evaluator truth.
Include clear, faulty and occluded/ambiguous scenes; some failures cannot be
diagnosed from an image alone. Asking for another view or a sensor measurement
can be correct. Do not supply contact labels, private state or evaluator hints
in prompts, overlays or filenames.

Acceptance: compare instrument-only, instrument-plus-baseline-vision and
instrument-plus-Cosmos conditions on the same held-out cases and declared
budgets. Measure false reassurance, false alarms, abstention, diagnostic cost
and the effect on final scientific validity. Keep this perception comparison
separate from the primary three-way rehearsal experiment before combining them.
Pin the actual available checkpoint, inference interface and hardware; qualify
memory and latency before committing to a particular Cosmos variant.

Basis: [Cosmos 3](https://research.nvidia.com/labs/cosmos-lab/cosmos3/) supports
physical reasoning from images and video. This motivates testing the capability;
it is not evidence of accuracy on laboratory measurement validity.

### 3. Reusable scientific tasks in Isaac Lab-Arena — infrastructure extension

Package the qualified balance-support diagnostic as the first task with scene,
robot/actuator, objects, observations, reset distribution, termination and metrics
defined separately. Add a second task only after the first works through the
actual upstream API. Maintain a boundary between high-level scientific planning
and low-level robot policies so either can be replaced independently.

Acceptance: pin an upstream Arena version, run an integration test through its
real evaluator, preserve our scientific metrics and demonstrate independent
resets. Measure supported parallel counts (for example 1, 8 and 32 where feasible),
wall time, memory, correctness and physics backend. Distinguish rendering,
inference and physics costs; report unsupported configurations honestly.

Basis: [Isaac Lab-Arena](https://developer.nvidia.com/isaac/lab-arena) provides
modular task setup and GPU-parallel policy evaluation. Its page still describes
agentic evaluation/root-cause analysis as forthcoming. Our adapter must target
available APIs, not assume those future capabilities exist.

### 4. Observation-to-intervention benchmark episodes — research artifact

Export synchronized observation clips, public device logs, agent actions and
measurement lineage, with independent evaluator labels in a separate partition.
Build paired episodes: the same underlying fault evaluated with observation
alone and with permission to request evidence and intervene. Pair initial
conditions, not hidden final-state access. Split by underlying scene/fault
configuration so frames from one episode cannot leak across train/test sets.

Acceptance: determine whether an agent can progress from detecting a questionable
state to an effective diagnostic and a valid conclusion. Retain unsuccessful
interventions and ambiguous cases. Release original simulated data and metadata
with explicit scope; do not claim membership in, compatibility with or results
on another benchmark without actually establishing them.

Basis: NVIDIA's [XR AI laboratory collaboration](https://developer.nvidia.com/xr/xr-ai)
describes LabOS and LabSuperVision. These are relevant precedents for laboratory
perception and assistance. Our intended distinction is experimentally consequential
action and reproducible scientific-outcome scoring. No XR headset or LabOS
integration is required for this extension.

### 5. Simulate the experiment's physical process — gated multiphysics extension

User broadened scope on 2026-10-20 to include fluidics and solid mechanics.
Extend beyond robot/fixture dynamics to physical sample processes when they
support a meaningful scientific-agent experiment. This is intended exploratory
scope, not a commitment to implement every solver or candidate below.

Relevant stack:

- [NVIDIA Warp](https://developer.nvidia.com/warp-python): GPU programming for
  custom computational physics, including fluids and elastic materials.
- [Newton](https://developer.nvidia.com/newton-physics): modular robotics physics
  built on Warp, with deformable and granular solvers among its capabilities.
  Qualify the particular solver needed; do not assume arbitrary liquid handling,
  fracture or constitutive behavior is implemented by installing Newton.
- [PhysicsNeMo](https://developer.nvidia.com/physicsnemo): physics-ML models and
  surrogate training for domains including fluid dynamics and structural mechanics.
  It is not a universal pretrained laboratory simulator. Training data, boundary
  conditions and independent validation remain necessary.

Candidate work packages, in proposed feasibility order:

| Candidate | Agent's scientific task | Physically consequential challenge | Completion gate |
|---|---|---|---|
| Viscosity-sensitive dispensing | Deliver a specified amount reliably while minimizing time and wasted sample; adapt aspiration/dispense timing | Commanded volume differs from delivered volume and can corrupt downstream concentrations | Reproduce independent transfer measurements across held-out conditions, conserve mass and separate calibration from evaluation |
| Microfluidic mixing | Select flow conditions or a mixer configuration meeting an outlet-uniformity target and pressure/sample constraints | A visually blended projection or coarse numerical solution can hide concentration heterogeneity | Validated flow/transport solver, spatial mixing metric, pressure checks and grid/time-step convergence before scoring agent optimization |
| Deformable specimen testing | Infer stiffness or compare structures under a specified loading protocol | Alignment, boundary conditions and loading rate can change the inferred response | Verify an elastic reference case first; independently validate each added nonlinear/viscoelastic model before interpreting energy absorption |

Literature anchors for investigation:

- [Optimization of liquid handling parameters for viscous liquid transfers with
  pipetting robots, a “sticky situation”](https://doi.org/10.1039/D3DD00255A),
  Digital Discovery (2024). Relevant to parameter calibration on real pipetting
  robots. Full methods/data extraction and reuse checks are still required;
  the publisher blocked full-text retrieval during this scoping pass.
- [Stroock et al., Chaotic mixer for microchannels](https://doi.org/10.1126/science.1066238),
  Science (2002). Relevant starting point for low-Reynolds-number mixing;
  reproducing its three-dimensional grooved geometry is a separate validation
  task, not something a generic 2D diffusion demo establishes.
- Existing BEAR material records remain the experimental anchor for the materials
  campaign. A linear-elastic model alone does not reproduce their nonlinear
  energy-absorption tests.

Implement sample-process solvers behind a separate scientific-provider interface
with explicit units, geometry/material parameters, boundary conditions, solver
version, uncertainty/validity domain and provenance. Exchange device actions and
measurements with the robotics environment rather than requiring an engine
migration. Rigid contact, continuum physics, recorded data and learned surrogates
must remain identifiable in every result.

An ambitious follow-on is **fidelity-aware rehearsal**: let the agent decide
whether a cheap surrogate is adequate or a more expensive solver/diagnostic is
needed before making a recommendation. Compare fixed cheap, fixed reference and
adaptive fidelity under declared budgets. Evaluate on an independent reference
or held-out experimental measurements; never use a surrogate to grade itself.
Report error, scientific validity and all relevant simulation/training costs.
This test follows qualification of one physical process; it is not implemented yet.

### Demonstration target

An agent observes an apparently superior candidate, identifies uncertainty about
the measurement, chooses a rehearsal or diagnostic, executes the physical check,
and retains or revises its recommendation with evidence. This is a target to
test, not a scripted success or promised finding. Preserve the initial answer,
actual observations, action sequence, cost and final answer for review.

### Goal maintenance and current status

User instruction, 2026-10-20: keep the goal aligned with the actual agreed research objective as scope evolves; routine alignment does not require another permission request.

This objective supersedes the earlier instrument-library objective. Research work is **in progress**, not complete. The native goal tracker remains on the older `usageLimited` objective because its available API can change status but cannot edit the objective or replace an unfinished goal. Do not mark that goal complete merely to bypass this limitation. This document is the maintained project objective until the native tracker supports replacement.

Before the physical-cell milestone: 93 exploratory real-LLM episodes across the earlier small-model runs and Qwen3-4B development runs; 114 passing software/evidence tests. A two-candidate BEAR mission now connects live contact-derived weighing to published compression energy and a scored scientific recommendation. A selected physical fault reverses the apparent ranking; diagnostic recovery restores it. The latest three-condition run produced valid direct and rehearsal-access conclusions, but its agent never called rehearsal. **No rehearsal advantage has been demonstrated.** All failed development runs are retained. The [research console](research-console.md) provides interactive balance controls, trace playback and camera evidence. GPU PhysX contact qualification passed at 1/8/32 fixtures with independent intervention checks; [timings and limits](gpu-contact.md). A bounded live GPU rehearsal API now passes reset/recovery and information-boundary checks for four cases; it is not yet connected to the materials LLM runner. A frozen four-placement comparison scored 4/4 direct, 1/4 extra reasoning and 4/4 rehearsal access, with no rehearsal calls. The archived Cosmos-Reason2 Hugging Face collection redirects to Cosmos3. The public `nvidia/Cosmos3-Edge` checkpoint is the replacement candidate; account access is not the current blocker. Inference/runtime qualification has not run. See [experiment status](rehearsal-experiments.md) for remaining gates.

## Current foundation

| Component | Evidence | Remaining gap |
|---|---|---|
| Materials | Eight-experiment physical reference campaign; 56 placements; zero unintended contacts | Prepared samples and replayed compression data; no fabrication/fracture simulation |
| Biology | Three-plate physical campaigns in two configurations; outage waits, placement recovery, analysis of 237 formulations | No biochemical kinetics or fresh independent biological repeats |
| Semiconductor | Four-tip contact fixture; rejected edge contact and recovery; 18-position physical mapping campaign | Synthetic film geometry; published measurements rather than electrical physics |
| Shared infrastructure | Configurable contracts, budgets, provenance, traces, occupancy, dependencies and separate scientific/operational scoring | Campaign-wide scientific-agent tool integration |
| Hardening | 49 software tests and 14 fixed contract cases passed at the baseline | Broader physical seeds and layout perturbations |
| Agents | Earlier single-plate agent experiments | Comparative LLM evaluation and learned policies for these three campaigns |

Reference-policy success is not evidence of LLM performance. The visual equipment gallery is not a physics-qualified instrument library. Current robot skills use privileged-state IK internally. Arbitrary layouts, mobile robots and general collision-aware planning are not supported.

See [evidence](campaign-evidence.md), [hardening](hardening.md), [setup views](setups.md) and [runbook](hackathon-runbook.md).

## Before the event

1. **Freeze and disclose the foundation.** Record the prepared commit and distinguish it from event contributions. Confirm rules on prepared code. Do not advertise earlier work as created during the event.
2. **Reproduce on team hardware.** Give a teammate the runbook. Confirm repository access, pinned runtime, data checksums and one complete physical smoke run on each assigned simulator machine. Local RTX 4080 validation does not qualify other GPUs.
3. **Freeze evaluation.** Use equivalent tools, observations, budgets and scientific data across agents. Preserve evaluator-only information. Keep final evaluation cases separate from tuning; existing public cases are not a confidential blind set.
4. **Prepare integration and demonstration.** Define inventory, action, measurement-reading and submission tools; prepare result tables and a clearly labelled reference-policy recording. Record the remaining integration work as event work.

Completion gate: another teammate can reproduce a contract case and physical run, locate the result and explain its limitations.

## During the event

The primary comparison is the same LLM with direct execution, additional reasoning without rehearsal, and simulation rehearsal. Keep a deterministic reference policy as an engineering control. Report actual inference and simulation costs alongside common budget caps. Do not attribute automatic skill-level recovery to the LLM. Rehearsal worlds must be separate from final evaluation cases.

| Track | Deliverable |
|---|---|
| Agents | Agent connector including bounded scientific measurement access, planning and recovery |
| Simulation | Stable execution, failure injection and physical validation of selected cases |
| Evaluation/science | Frozen comparison, information-boundary audit, metrics and provenance |
| Demo/integration | Visible plan → action → failure → recovery → measurement → scored recommendation |

Day 1: complete one LLM-driven materials campaign and establish the basic comparison.

Day 2: execute the fixed comparisons, investigate failures, physically validate representative cases, freeze code and produce the submission. Reserve the final working block for packaging; stop adding features.

Use contract runs for breadth and physical runs for selected cases. Label those evidence modes separately. Decide run counts after measuring throughput; do not promise statistical power from a handful of seeds.

Report completion/recovery rates, unsafe and rejected actions, scientific recommendation quality, experiment use, wall time and tokens. Log model/version, agent configuration, seed, simulator/code revision and source hashes.

Completion gate: a recorded and reproducible LLM-controlled campaign with a meaningful failure/recovery, a scientific conclusion and an honest comparison against the basic agent.

## Defer

Mobile manipulation, arbitrary layouts, full scientific surrogates, learned low-level control and a comprehensive equipment catalogue remain later research tracks. Preserve extension interfaces without making these hackathon acceptance requirements.

## Event information and unresolved rules

Checked 2026-10-20: the [current agenda](https://llmhackathon.github.io/agenda/) states October 21–22, 2026, with a common deadline of October 23 at 00:00 UTC (01:00 Europe/London). It describes a video up to four minutes and a write-up up to one page.

The [submission page](https://llmhackathon.github.io/submission/) still states a September deadline and a two-minute video. Resolve this conflict and prepared-code eligibility through current organizer announcements before submission. No organizer confirmation is recorded here. No public posting or repository publication is authorized by this document.
