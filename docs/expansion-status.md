# Autonomous scientific laboratory — overall goal and progress

Updated: 21 October 2026. **Overall status: implemented in bounded scenarios; broader goals remain open.**

This is the authoritative, collaborator-facing project tracker. It covers the
hackathon project: environment development, scientific workflows, infrastructure,
experiments, interactive demonstration and stretch goals. It is not a
24-hour schedule. Development and physical integration are the current priority;
additional agent comparisons are secondary except where needed for validation.
The built-in goal tracker now carries this broader hackathon objective as well;
it no longer targets the standalone instrument library.

## Goal

Build an extensible simulation platform for autonomous biology and materials
laboratories, grounded in published experimental workflows. Agents should be able
to interpret protocols, plan and schedule work, operate instruments and robots,
track samples, diagnose invalid measurements, revise execution and make scientific
decisions. Configurable layouts, instruments, workflows and measurement providers
must allow new experiments without rebuilding the environment around one demo.

The central capability is **“Rehearse before you experiment.”** An agent can test a
candidate experimental plan in independent simulated laboratories, inspect failure
evidence, revise the plan, and execute it in a separate evaluation environment.
The target is protecting the scientific conclusion, not merely completing motions.

The research question is whether access to simulation rehearsal improves scientific
validity compared with direct execution and a matched additional-reasoning budget.
A positive result is not an acceptance requirement: failures and null results must
be preserved. No general autonomy, new-material discovery or empirical validation
is claimed from the current bounded demonstrations.

## Scope and architecture

- **Domains:** biology and materials; wet-lab chemistry is not a target domain.
- **Workflow layer:** literature/source provenance, dependencies, resources,
  controls, sample identities, executable plans and explicit scientific scoring.
- **Environment layer:** configurable rooms and workstations, realistic device
  state/interlocks, loading interfaces and replaceable measurement providers.
- **Physical layer:** Isaac robot motion, grasp/contact evidence, transport,
  docking and instrument handoffs. Extend toward learned embodied control.
- **Agent layer:** public observations/actions, independent rehearsal, diagnostics,
  recovery and eventual budgeted autonomous experiment selection.
- **Evaluation layer:** hidden evaluator evidence, separate rehearsal/evaluation
  worlds, frozen cases, operational and scientific scores, costs and provenance.
- **Operator layer:** reproducible launch/shutdown, GPU ownership, live inspection,
  replay, evidence capture and eventual second-machine reproduction.

NVIDIA integrations must contribute a useful capability: Isaac for physical
execution, Arena for reusable task evaluation, Warp for numerical process models,
and Cosmos for evaluated visual scientific diagnosis. Their presence alone does
not establish scientific success or novelty.

## Hackathon goal tracker — all ten workstreams

These ten workstreams are the hackathon scope, including the ambitious extensions.
They are not a separate post-hackathon project. Open items remain open until their
implementation and qualification are recorded. “Qualified” means the stated
bounded case has runtime evidence, not arbitrary-layout or workflow generalization.

| Goal | Where we are | What remains |
|---|---|---|
| **Configurable biology/materials labs** | Workflow dependencies, device capabilities, sample tracking, layouts and measurement-provider contracts work; physical three-station scheduler connected | Qualify additional configurations physically; preserve extensibility to new sourced workflows and device providers; arbitrary layouts are not automatically supported |
| **Mobile laboratory execution** | Preparation → measurement → archive works with actual grasping, secured transport, docking, handoffs and contact checks | Broader room layouts, perception-based docking and more general manipulation; current control uses exact state and IK |
| **Physical recovery** | Failed-dock wheel correction, a physical detour around a declared obstacle and mobile measurement support withdrawal qualified | Detect unexpected obstacles and replan online; qualify broader recovery cases without resetting sample custody |
| **“Rehearse before you experiment”** | Real LLMs can request independent physical rehearsals and execute afterward. Consequential diagnosis/fresh reweighing is now connected to the larger mobile workflow with a qualified reference controller | Agent-selected mobile diagnostic recovery and revised-plan transfer across unseen final cases; broader uncertainty distributions; no rehearsal advantage established by current comparisons |
| **Parallel laboratories** | Four complete mobile labs passed in one native GPU PhysX scene, including nonlinear jobs and bounded reset isolation; earlier two-process and 16-world Arena component evidence retained | Scale complete labs beyond four worlds; qualify live independent native controllers and agent orchestration; controlled resource/throughput measurements |
| **GPU scientific simulation** | Warp axial elasticity connected to physically loaded jobs. Nonlinear neo-Hookean provider passed 43 CPU and 43 GPU numerical checks, then four contact-loaded native fixtures and a complete four-world robot-delivered workflow with independent audits | Adaptive nonlinear campaigns, 3D deformation/contact, fracture/fluidics and empirical validation; the new provider is a reduced homogeneous constitutive solve |
| **Cosmos** | Native camera-conditioned inference and action integration work; image provenance verified. Three-angle diagnostics with improved illumination ran in the physical lab; latest model decisions still accepted biased measurements | Demonstrate useful visual diagnosis and successful physical recovery; current completed recovery attempts did not pass |
| **Biology** | Physical plate workflow, sourced measurements, controls and repeat-decision scoring work. Source plate plus two fresh physical preparations now executed with distinct simulated endpoint observations | Validate the unvalidated stochastic endpoint surrogate; general agent-selected independent-repeat campaigns, preparation/liquid handling and kinetics |
| **Autonomous experimentation** | Scientific decisions and sourced campaign interfaces work. A public-only GP-UCB reference now selected six experiments from each of two 12-candidate published-data catalogs and found each catalog optimum | LLM-directed acquisition, calibrated uncertainty and controls; native physical campaign execution, rehearsal-conditioned selection and broader held-out evaluation. Current adaptive runs use recorded-data contracts |
| **Operator infrastructure** | Browser launch/owned stop, persistent PID identity, observer restart, inherited GPU leases and real parent-death cleanup qualified. Native wall shows cameras, commands, mass lineage and bound independent audits | Full control-room integration and broader trajectory analytics, broader reliability qualification; second-machine reproduction remains deferred |

Only hackathon work in `autolab-sim` is active scope. Standalone instrument-library
work, gallery publication and unrelated model-building are excluded. Existing assets
may be used when they directly support a qualified hackathon workflow.

The frontend must make these capabilities inspectable without promising outcomes
that the backend or selected model has not produced. See the
[frontend demo guideline](frontend-demo-guideline.md).

## Strongest current integrated demonstration

Four mobile robots each carry a specimen through preparation, weighing, a nonlinear
elastic assay and archival in one native GPU scene. Partial external support
produces a real contact-based mass error. The reference controller inspects that
support, physically withdraws it, invalidates dependent observations, then weighs
and assays again before archival. All four complete workflows passed independent
audit with zero monitored robot/workstation contact.

In world 0, the reading changed from **2.944 g to 8.000 g**. For a fixed assay
energy, using that initial denominator would inflate J/kg by **171.7%**. This is
calculated from the two actual readings; it is not a materials ranking or a new
material discovery. The older classic reference corrected 7.529 g to 8.000 g.
Successful autonomous model-selected recovery in the native mobile workflow is
still an open gate.

## Evidence and scientific results

- [Current readiness audit](../reports/lab-readiness.json): open gates remain;
  earlier 24/24 and 29/29 milestones are historical scopes.
- [Latest five-check stretch audit](../reports/stretch-closure-006/qualification.json):
  **four passed, one not passed**. Passed: mobile diagnostic reweighing, parallel
  diagnostic isolation, independent controllers and fresh physical biology
  preparations. Not passed: native visual mobile recovery.
- [Mobile recovery](../reports/mobile-diagnostic-001/qualification.json).
- [Parallel diagnostic labs](../reports/parallel-diagnostic-facilities-001/qualification.json).
- [Independent parallel controllers](../reports/parallel-controlled-facilities-001/qualification.json).
- [Fresh biology repeats](../reports/biology-fresh-repeats-002/qualification.json):
  endpoint data are an **unvalidated stochastic surrogate**, not new empirical data.
- [Latest visual recovery attempt](../reports/mobile-visual-diagnostic-006/qualification.json):
  biased mass accepted. Earlier attempt 002 selected inspection/repair but failed
  response parsing; parser repair did not establish successful recovery.
- [Final controller comparison](../reports/expansion/final-controller-20261021-v2/status.json):
  scientific validity was direct **1/4**, extra reasoning **2/4**, rehearsal **2/4**.
  No advantage over extra reasoning is established. Four authored cases per
  condition are insufficient for a general performance claim.

The final expanded regression [passed 268 tests](../reports/native-labs-software-008/qualification.json), including live control channels, process ownership, coordinator finalization and recorded-trajectory integrity checks. Software tests,
physical qualification and scientific success are separate acceptance layers.
Failures remain in the evidence history; a scripted repair is never silently
substituted for an agent's decision.

## Latest accepted development — 21 October 2026

[Complete native nonlinear run](../reports/native-labs-operator-377890044d0f/qualification.json)
passed **four of four scientifically valid full mobile workflows** in one GPU scene.
Each robot physically grasped, transported, released, weighed, withdrew support,
reweighed, assayed and archived its specimen. Both the
[independent native audit](../reports/native-labs-operator-377890044d0f/native-audit.json)
and operator audit passed. All monitored robot/workstation contact peaks were zero.
The episode-boundary reset of world 0 preserved the other three specimens,
commands, results and jobs. This is bounded reference execution, not four LLMs.

The four nonlinear instrument loads were −100, −200, −300 and −400 N. Independent
Newton/energy checks agree with the Warp constitutive provider. This closes the
**robot-delivered nonlinear workflow** gate; it does not establish 3D deformable
contact, fracture, experimental calibration or new-material discovery. Observed
pipeline timing includes camera/IO overhead and is not a controlled speed benchmark.

The browser operator launches fixed validated presets, verifies worker PID/start
identity, stops only owned process groups and rediscovers jobs after an observer
restart. A real stop preserved interruption evidence; a separate deliberate
parent-death test [passed all five lifecycle checks](../reports/gpu-lifecycle-001/qualification.json).
Workers retain the kernel GPU lease through inherited file descriptors. No model
or simulator may overlap merely because its original launcher exited.

Earlier [campaign 004](../reports/native-rehearsal-004/campaign.json) finished its
physical workflow after losing coordinator supervision. Its independently recovered
report preserves that incident: four operational completions, **one valid and three
invalid scientific results**. It cannot be cited as normal coordinator completion
or clean throughput. The overlapping reference 008 was interrupted and is retained.

Two model-designed operator attempts failed response syntax before physics. A
fresh supplied-protocol rehearsal uses explicit command syntax and one declared
self-review; its model again kept the flawed plan despite recognizing partial
support. [Full execution](../reports/native-rehearsal-operator-7b584fcc238f/campaign.json)
now finished normally: four operational completions, **one valid / three invalid**
scientific results. Its owned model stopped and independent operation integrity
passed. These are separate development configurations, not matched evidence of
rehearsal benefit. No scripted repair is
substituted for the model's decision.

Live independent native scientific channels are now implemented: one outstanding
action per world, public sensor observations, observation revisions, bounded command
budgets and separate command histories. Different controllers can react to their
own measurement while other worlds advance. The [four-world instrument-fixture
qualification](../reports/native-live-control-fixtures-001/qualification.json)
passed with six public, feedback-selected commands per controller and an independent
physical/scientific audit. **Full live-controlled mobile execution is running**
in `reports/native-live-control-workflow-001`, using frozen different support
conditions. It is not yet accepted evidence.
This is not yet a Gym/Arena adapter or independent LLM orchestration.

The native observer also refuses to substitute another lab when a requested run
has no scene yet. Its audit label is bound to exact qualification bytes and intact
executed source snapshots. An interactive recorded-position scrubber is implemented and browser-checked
across different worlds and intermediate steps. It uses real sampled base, specimen
and tool positions, a metric scale and source hash; latest camera images remain
explicitly separate. It does not reconstruct unrecorded motion or camera frames.

## Evaluation and demo principle

**Make invisible AI behaviour observable. Make scientific evaluation intuitive.
Make every visual element carry evidence.**

The demo must show intermediate progress and trajectories alongside final results,
with operational completion, monitored safety and scientific validity as distinct
outcomes. AgentBoard and SafeLab motivate this design; paper references, concrete
UI requirements, coverage limits and metric definitions are recorded in the
[frontend guideline](frontend-demo-guideline.md#design-philosophy-and-research-grounding).
These are requirements to implement and qualify, not claims of benchmark parity.

## Next development priorities

The user has confirmed **highest impact first, all ten workstreams and stretch
goals in scope**. Environment plumbing and graphics serve scientific capabilities;
their completion must not displace the most consequential demonstrations.

1. **Protect the conclusion:** actual model-authored diagnosis/revision from
   physical rehearsal observations, followed by separate complete mobile-lab
   execution on frozen variations. Preserve operationally complete but invalid
   results. Never substitute a scripted repair for the model's chosen plan.
2. **Make experimentation adaptive:** uncertain predictions, experiment budgets,
   controls and specimen selection through public measurement interfaces; connect
   that decision loop to physical execution and rehearsal. The first reference
   acquisition tool is implemented; it is not yet an LLM physical campaign.
3. **Scale complete laboratories:** extend the qualified four-world scene to
   live independent controllers, heterogeneous cases and larger batches, with
   actual contact custody, independent jobs/reset, measured resources and an
   evidence-bearing live wall. Not merely many rendered rooms or arm trajectories.
4. **Useful visual scientific recovery:** demonstrate that camera-conditioned
   diagnosis changes physical action and scientific validity. Cosmos remains an
   important open gate; an input-provenance pass is insufficient.
5. **Richer scientific processes and biology:** nonlinear material providers,
   independent biological preparations and appropriate observations, explicit
   domains, controls and separate numerical/physical/empirical validation layers.
6. **Broader embodied environments:** additional qualified layouts, unexpected
   obstacle sensing and online replanning, perception-based docking, more general
   manipulation, and a reusable native Gym/Arena interface.
7. **Make evidence usable:** interactive supervision, progress/trajectory and
   monitored-safety evidence, owned-service reliability and actual second-machine
   reproduction when compatible hardware is available.

Additional large agent comparisons remain secondary to development and necessary
capability validation. No item above is removed from the hackathon scope.

The [native lab guide](native-parallel-labs.md),
[scientific rehearsal guide](native-scientific-rehearsal.md),
[nonlinear provider guide](nonlinear-material-provider.md) and
[adaptive acquisition guide](adaptive-materials.md) contain reproduction commands
and explicit scope limits. Three-angle Cosmos attempts 004–006 still accepted
biased mass or failed formatting; useful camera-conditioned recovery remains open.
Two six-experiment GP-UCB campaigns on published-data catalogs passed their recorded
contract workflows; native physical and LLM-directed acquisition remain open.

Repeated validation is needed before describing these capabilities as robust.
Presentation videos and paper figures remain deferred. The requested future figure
concept is many slightly different laboratory configurations with corresponding
results; no figure production is scheduled here.

## How collaborators should start

- [Project overview](../README.md).
- [Experimental runbook](expansion-runbook.md): execution and validation commands.
- [Physical facility guide](physical-facility.md): physical control and observer.
- [Historical development log](expansion-history-20261021.md): preserved milestones,
  failures and engineering decisions; historical queued/running statements are not
  current process status.
## Tracker maintenance

Update this document when scope, implementation or evidence changes. Link the
actual run artifact and state its limits. A feature is not qualified merely because
code exists; a model executing commands is not proof of scientific success.

The application’s built-in goal text is stale and cannot be edited through the
available status-only API. The user's current direction is authoritative: work
only on this hackathon project and its stretch goals. Do not resume the unrelated
instrument-library objective from automatic goal reminders.
