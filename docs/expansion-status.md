# Autonomous scientific laboratory — overall goal and progress

Updated: 21 October 2026. **Overall status: implemented in bounded scenarios; broader goals remain open.**

This is the authoritative, collaborator-facing project tracker. It covers the
hackathon project: environment development, scientific workflows, infrastructure,
experiments, interactive demonstration and stretch goals. It is not a
24-hour schedule. Development and physical integration are the current priority;
additional agent comparisons are secondary except where needed for validation.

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
| **Parallel laboratories** | Two complete process-isolated labs ran concurrently and passed; separate public-API controllers qualified. Separately, native Arena tasks ran across 16 worlds | Complete labs in native GPU-batched worlds, larger scale, independent agent orchestration and measured isolation/throughput |
| **GPU scientific simulation** | Numerically verified Warp axial elasticity connected to physically loaded instrument jobs | Nonlinear deformation, fracture/fluidics and experimental validation; select explicit model/task acceptance before claiming a new capability |
| **Cosmos** | Native camera-conditioned inference and action integration work; image provenance verified. Three-angle diagnostics with improved illumination ran in the physical lab; latest model decisions still accepted biased measurements | Demonstrate useful visual diagnosis and successful physical recovery; current completed recovery attempts did not pass |
| **Biology** | Physical plate workflow, sourced measurements, controls and repeat-decision scoring work. Source plate plus two fresh physical preparations now executed with distinct simulated endpoint observations | Validate the unvalidated stochastic endpoint surrogate; general agent-selected independent-repeat campaigns, preparation/liquid handling and kinetics |
| **Autonomous experimentation** | Scientific decisions and sourced campaign interfaces exist | Adaptive experiment selection using uncertainty, budgets and controls; rehearsal-conditioned execution and held-out evaluation |
| **Operator infrastructure** | Launcher, GPU ownership, APIs, live observer, replay, evidence capture and audits work; frontend design guide written | Second-machine reproduction; interactive frontend/supervisor integration and broader reliability qualification |

Only hackathon work in `autolab-sim` is active scope. Standalone instrument-library
work, gallery publication and unrelated model-building are excluded. Existing assets
may be used when they directly support a qualified hackathon workflow.

The frontend must make these capabilities inspectable without promising outcomes
that the backend or selected model has not produced. See the
[frontend demo guideline](frontend-demo-guideline.md).

## Strongest current integrated demonstration

A mobile robot carries a specimen through preparation, weighing, an elastic assay
and archival. Partial support by another object produces a real contact-based
mass error. A reference controller diagnoses the support, physically withdraws it,
invalidates dependent observations, then weighs and assays again before archival.

The qualified authored case changed the measured mass from **7.529 g to 8.000 g**,
correcting a **6.26% specific-energy overestimate**. This demonstrates consequential
physical recovery by a reference controller, not successful autonomous Cosmos
reasoning. Separate complete labs have also run different diagnostic/obstacle
cases concurrently.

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

The latest recorded software regression is [210 passing tests](../reports/readiness-software-20261021-evidence-final/qualification.json). Software tests,
physical qualification and scientific success are separate acceptance layers.
Failures remain in the evidence history; a scripted repair is never silently
substituted for an agent's decision.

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

1. Improve and qualify visual scientific diagnosis; distinguish camera visibility,
   interface/parser problems and model decisions. Preserve unsuccessful trials.
2. Extend the complete laboratory execution path toward native parallel worlds;
   test contact/sample/job/reset isolation and measure throughput and GPU memory.
3. Broaden facility layouts and physical recovery without weakening custody,
   collision, docking or measurement-validity checks.
4. Complete second-machine reproduction when compatible hardware is available.
5. Extend biology and materials process fidelity and adaptive campaigns through
   explicit, separately validated providers rather than unsupported realism claims.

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
