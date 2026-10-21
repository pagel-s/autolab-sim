# Autonomous scientific laboratory — overall goal and progress

Updated: 21 October 2026. **Overall status: implemented in bounded scenarios; broader goals remain open.**

This is the authoritative, collaborator-facing project tracker. It covers the
whole project, including the instrument library, environment development,
scientific workflows, infrastructure, experiments and stretch goals. It is not a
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

## Current goals and acceptance

“Qualified” below means the stated bounded case has recorded runtime evidence.
It does not imply generalization to arbitrary layouts, specimens or workflows.

| Workstream | Verified position | Remaining goal / acceptance |
|---|---|---|
| Configurable environments | Workflow/device/sample contracts and a physical three-station scheduler operate | Qualify additional room layouts and workflows end to end; preserve reusable interfaces |
| Reference-grounded equipment | Library records 33 gallery entries covering 17 core types, 7 optional categories and supporting assets; latest modular robot revision has 24 passing test files and is published for review | Visually accept the latest robot revision; audit shared interfaces; qualify collision/loading geometry where used physically |
| Physical manipulation | Actual grasp, transport, release/contact checks and endpoint recovery | Broader object/layout robustness and learned or perception-driven control; current skills use exact state and IK |
| Mobile laboratory | Preparation → measurement → archive, wheel-driven docking correction and a declared-obstacle detour qualified | Larger workstation networks, unexpected-obstacle perception/replanning and perception-based docking |
| Scientific validity and recovery | Physical split-support weighing bias, inspection, support withdrawal, invalidation of stale jobs and fresh weighing qualified | Additional meaningful failure mechanisms, agent-selected flexible recovery, late abstention and reopening archived samples |
| Rehearsal | Agent-selected diagnostics and independent full-robot rehearsal rollouts execute | Reliable transfer to unseen final cases; broader uncertainty distributions and parallel complete-workflow rehearsal |
| Parallel labs / Arena stretch | Two process-isolated complete labs run concurrently with separate public-API controllers; native Arena separately qualified at 16 worlds | Native GPU-batched complete labs, per-world agent orchestration and measured scaling/isolation of complete workflows |
| GPU scientific simulation stretch | Numerically verified bounded axial elasticity connected to physically loaded instrument jobs | Richer process models with explicit qualification; nonlinear deformation, fracture and fluidics are not implemented capabilities |
| Cosmos visual stretch | Native camera-conditioned actions and image/provenance capture work | Useful visual diagnosis and successful recovery against independent physical evidence; latest recovery attempts did not pass |
| Biology closure | Source plate plus two fresh physically handled preparations, stable preparation-specific endpoint observations | Validate the stochastic endpoint surrogate; general agent-selected repeats, preparation/liquid handling and kinetics |
| Autonomous experimentation | Sourced campaign interfaces and agent scientific decisions exist | Budgeted adaptive selection using uncertainty, controls and rehearsal, evaluated on held-out campaigns |
| Infrastructure and portability | Launcher, external control API, service ownership/cleanup, live observer, replay and independent audits | Second-machine reproduction and additional robustness qualification; no currently running service is implied |

These are overall goals, not a claim that every ambitious extension is already
implemented. The choice and acceptance criteria for a new process model should be
specified before reporting it as an achieved stretch feature.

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
- [Five-check stretch audit](../reports/stretch-closure-001/qualification.json):
  **four passed, one not passed**. Passed: mobile diagnostic reweighing, parallel
  diagnostic isolation, independent controllers and fresh physical biology
  preparations. Not passed: native visual mobile recovery.
- [Mobile recovery](../reports/mobile-diagnostic-001/qualification.json).
- [Parallel diagnostic labs](../reports/parallel-diagnostic-facilities-001/qualification.json).
- [Independent parallel controllers](../reports/parallel-controlled-facilities-001/qualification.json).
- [Fresh biology repeats](../reports/biology-fresh-repeats-002/qualification.json):
  endpoint data are an **unvalidated stochastic surrogate**, not new empirical data.
- [Latest visual recovery attempt](../reports/mobile-visual-diagnostic-003/qualification.json):
  biased mass accepted. Earlier attempt 002 selected inspection/repair but failed
  response parsing; parser repair did not establish successful recovery.
- [Final controller comparison](../reports/expansion/final-controller-20261021-v2/status.json):
  scientific validity was direct **1/4**, extra reasoning **2/4**, rehearsal **2/4**.
  No advantage over extra reasoning is established. Four authored cases per
  condition are insufficient for a general performance claim.

The latest recorded software regression is 205 passing tests. Software tests,
physical qualification and scientific success are separate acceptance layers.
Failures remain in the evidence history; a scripted repair is never silently
substituted for an agent's decision.

## Development in progress — 21 October 2026

The visual diagnostic interface now supports named camera views with per-image
hashes and preserves the model’s selected action. A three-angle physical Cosmos
qualification is running as `reports/mobile-visual-diagnostic-004/`; no outcome is
claimed until its terminal reports and independent audit are inspected.

[Frontend demo guideline](frontend-demo-guideline.md) specifies the proposed
interactive control room, parallel laboratory wall, decision/evidence timeline,
scientific consequence panel and required supervisor integrations. It distinguishes
existing observation APIs from proposed launch/control features. No frontend
implementation is implied by the design document.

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
- [Instrument library revision](https://github.com/pagel-s/labverse-public/tree/feat/3d-robot-shared-interface-review/frontend/public/instrument-studio):
  published, with latest robot visual acceptance still pending.

## Tracker maintenance

Update this document when scope, implementation or evidence changes. Link the
actual run artifact and state its limits. A feature is not qualified merely because
code exists; a model executing commands is not proof of scientific success.

The application’s built-in goal still contains the older instrument-library
objective. Its available API can change status but cannot edit or replace an
unfinished objective. This document is the authoritative overall project tracker;
the old goal must not be marked complete simply to replace its wording. Replacing
that built-in objective requires an application-side capability not available to
this session. No overall project completion is implied by its status.
