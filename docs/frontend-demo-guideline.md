# Frontend demo guide — Rehearse before you experiment

Updated: 23 October 2026. This is a design and implementation guide, not a claim
that every screen or control described below already exists. The current project
status and evidence are in [the overall tracker](expansion-status.md).

The [scientific control room](scientific-control-room.md) now implements the main
read-only operator screen on port 8797: full furnished room, exact native robot
replay, model request, inspectable program graph, journal boundaries, separate
scientific/operational outcomes and material readbacks with matching cameras.
Independent correspondence reviews passed 105 checks each; software qualification
146 passed 755 tests. Desktop and phone inspection passed the documented manual
checks. The current requested fresh rehearsal remains queued, and the historical
completed example is explicitly labelled a fixed procedure. Configuring or
launching new experiments through this UI, independent scientific agents per
world and useful autonomous diagnostic recovery remain development targets.

The new[application console](scientific-applications-console-v1.md) on8804 now puts the scientific objective, failure mechanism, actual selected tools and acquired evidence before the detailed room view. It keeps source-backed adaptive experiments and native engineering-reference physics visibly separate.110 passed58 HTTP/provenance/attribution checks; browser QA covered desktop and phone layouts. No configure/launch control, general safety qualification or successful autonomous recovery is inferred.

## Full laboratory and physics must be visible

The user explicitly rejected a demonstration dominated by a tiny robot in a
simplified cell. The flagship view must put the furnished room and its functional
workflow first, with parallel room variations and an inspectable instrument
process. Existing cells remain useful validation fixtures, not evidence that the
large environment is complete.

The current observer now links the completed furnished-room route, the qualified
standalone spatial solver replay, and the new integrated four-port room attempt
separately. For computed room jobs, camera selection exposes native close-ups of
the solved specimen and actuators; a separate orbit view loads that same job's
hash-checked 3D nodes. Label the rigid handling/deformable process bridge, authored
material assumptions, pending qualification and failed attempts clearly.

The remaining integration target is a useful model-selected diagnostic and
revision in the larger room, plus independently controlled parallel variations.
The coherent observer is implemented; it must continue to expose actual outcomes
as those capabilities progress. Furniture count, process completion and software
test count cannot substitute for scientific capability.

## Product promise

**Before an AI scientist runs an experiment, let it test whether the experiment
can be trusted.**

Build an interactive scientific control room where a visitor can configure a lab,
watch a robot execute an experiment, inspect an agent's decisions, see why a
measurement is questionable, and follow a diagnostic through to its scientific
consequence. The memorable moment is a result being challenged and rechecked.

The interface should communicate the experiment's question and its changing
evidence before exposing implementation details. A viewer should understand the
goal within ten seconds and find the underlying evidence within two clicks.

## Design philosophy and research grounding

**Make invisible AI behaviour observable. Make scientific evaluation intuitive.
Make every visual element carry evidence.**

This means exposing released observations, selected actions, state transitions,
measurement lineage and evaluation evidence. It does not mean inventing or
revealing a private internal monologue.

Two research foundations inform this design:

- **AgentBoard (NeurIPS 2024)** combines success with intermediate progress and
  analytical trajectory visualization. Its progress definition tracks the best
  state/subgoal match reached so far; that differs from current valid laboratory
  state after a measurement is invalidated. See the [paper, §2.2 and analytical
  evaluation](https://proceedings.neurips.cc/paper_files/paper/2024/file/877b40688e330a0e2a3fc24084208dfa-Paper-Datasets_and_Benchmarks_Track.pdf)
  and [proceedings record](https://proceedings.neurips.cc/paper_files/paper/2024/hash/877b40688e330a0e2a3fc24084208dfa-Abstract-Datasets_and_Benchmarks_Track.html).
- **SafeLab (ICML 2026)** evaluates safe success over the whole trajectory, so
  reaching the endpoint cannot erase an earlier safety violation. Its safety
  diagnostics are domain-specific and do not certify every laboratory hazard.
  See the [proceedings and paper](https://proceedings.mlr.press/v306/bai26e.html).

The following are **our implementation requirements inspired by those findings**,
not claims that the current backend implements either benchmark or reproduces its
results.

### Four independent evaluation dimensions

| Dimension | What the visitor should see | Evidence rule |
|---|---|---|
| Progress | Declared workflow milestones, current valid progress and best historical progress | Use versioned task predicates and observations; never equate action count with progress |
| Operational completion | Whether the specimen/workflow reached its required terminal state | Separate scheduler completion, handoff checks and overall run qualification |
| Monitored safety | Violations, their times, relevant thresholds and monitoring coverage | An unmonitored hazard is unknown, not safe; recovery does not remove earlier violations |
| Scientific validity | Whether measurements, controls and the conclusion satisfy the task's scientific criteria | Use independent evaluation with provenance, freshness and dependent-result invalidation |

Do not collapse these dimensions into one “success” badge. The audience should be
able to recognize **completed but scientifically invalid**, **completed with a
monitored safety violation**, **partially completed with useful diagnostics**, and
**completed with valid evidence under the declared safety checks**.

Current evidence is strongest for contact checks, custody, docking, stale
measurement handling and scientific scoring. Spillage, fragile-glass damage,
biological contamination, thermal safety and universal force-limit validation are
not comprehensively modeled. Do not label the whole laboratory “SafeLab-safe” or
reuse that paper's numerical thresholds without task-specific qualification.

### Evidence-bearing visual components

- A workflow graph with **pending / executing / completed / invalidated / failed**
  milestone states. Inspection, recovery and rereads should appear as branches or
  loops, making non-progress and meaningful recovery distinguishable.
- A synchronized trajectory with navigation, manipulation, jobs, released
  observations, decisions, rejections, interventions and evaluator events.
- A progress curve that can show current validity decreasing after an intervention;
  label a separate historical-best curve if provided. Freeze predicate/weight
  definitions before evaluated comparisons. Alternative valid plans remain allowed.
- A safety lane with the actual recorded signal, units, threshold/version,
  violation time and coverage gaps. Threshold crossings persist in episode history.
- A scientific-evidence lane linking each conclusion to its specific measurements,
  controls, preparations and subsequent invalidations.
- Comparative tiles that show progress, completion, monitored violations, scientific
  validity and cost together. Missing values stay explicitly missing.

For an aggregate **safe completion rate under declared monitors**, define the
population, terminal-completion predicate, monitor coverage and violation rule
before running. Episodes with incomplete monitoring must not be silently counted
as safe. This local metric is not automatically SafeLab's published SSR. Likewise,
our workflow progress display is not an AgentBoard reproduction without matching
its task annotations and definition.

Every plotted point, milestone and alert should support **Inspect evidence**:
run/world ID, action or observation ID, physics step/time, provider or sensor,
threshold/configuration version and source artifact. A graphic without supporting
evidence should be omitted or clearly marked as a schematic/proposed feature.

The native wall now implements a bounded **Scientific evidence timeline** per
world: actual support-force observations, regrasp/withdrawal invalidations, mass
acquisitions, assay provider/elastic energy and command outcomes in recorded step
order, linking the original event artifact. Regrasp invalidates the displayed
current mass as well as backend measurements. The contact tile uses the recorded
monitor threshold and states body/workstation coverage and omitted hazards.
This is an event ledger, not the proposed predicate-weighted progress curve or
a claim of complete safety monitoring. Closed mobile evidence and browser QA are
in `reports/native-placement-observer-review-001`.

## Current foundation and integration boundaries

Reuse the working console and backend contracts. A framework migration is not
required to deliver this experience.

| Existing surface | Source / behavior | Implication for the frontend |
|---|---|---|
| Research console | `viewer/index.html`, `labenv/research_viewer.py`, `scripts/serve_research.py`; default port 8785 | Extend current live, facility, biology and replay views before replacing the backend |
| Human evidence viewer | `/api/catalog`, `/api/state`, `/api/frame.png`, saved `/reports/` resources | Human reviewer surface with evaluator access; never supply its report access to benchmark agents |
| Interactive balance fixture | `/api/reset`, `/api/action`, `/api/rehearse` | These controls belong to the fixture. They do not launch/reset the entire mobile laboratory |
| Physical facility controller | `labenv/physical_facility_api.py`: `/health`, `/observe`, `/actions`, `/step` | Actual physical actions and preconditions; separate controller process, one action owner |
| Physical reset | Logical-only reset is rejected; a new episode requires a fresh physical process | A proposed “New episode” button must invoke a supervisor and physical initialization |
| Agent API browser access | Loopback API rejects browser-origin mutations | Add a narrow same-origin operator gateway for interactive control; do not remove this boundary merely to connect the UI |
| Evidence and runtime | Per-run reports, scheduler transitions, camera frames, model calls, qualifications | Treat recorded timestamps and manifests as authoritative; do not derive scientific success from animation completion |

See [the research console guide](research-console.md), [physical facility guide](physical-facility.md)
and [experimental runbook](expansion-runbook.md) for current executable commands.
The runbook and source are authoritative when an older screenshot or guide differs.

## The experience to build

### 1. Mission and laboratory setup

Open with a large laboratory view and a concrete mission, not a grid of internal
JSON reports. Suggested materials mission:

> Compare two structures for energy absorption under a mass constraint.
> Produce a recommendation supported by valid measurements.

Show a compact mission card: scientific question, specimen identities, required
measurements, resource budget and source reference. Link the exact workflow/source
record used by the selected run. Mark any authored deviation from that source.

Provide a scenario drawer with:

- Domain: **Materials** or **Biology**.
- Workflow and source/version; specimen or prepared-plate selection.
- Qualified laboratory layout, available devices and station assignments.
- Controller: reference policy, configured LLM, or configured visual model.
- Execution condition: direct, additional reasoning, or rehearsal access.
- Rehearsal configuration and budget; final evaluation configuration kept separate.
- Episode seed and declared uncertainty profile, visible to the operator only
  where appropriate for the experimental protocol.

Keep qualified presets immediately runnable. A layout editor may allow arbitrary
stations and routes, but new configurations must be labeled **unqualified** until
physical qualification succeeds. Validate capability/resource dependencies before
launch. Export the configuration and its content hash.

Selecting a fault for a demonstration creates an authored development case. It
does not become a blinded evaluation by hiding its toggle in the interface.

### 2. Laboratory control room

The main view should use roughly two-thirds of the screen for the actual physical
scene and one-third for the mission, selected action and evidence. A narrow bottom
timeline provides temporal navigation. Use a collapsible rail for lab instances.

Suggested desktop arrangement:

```text
Mission / workflow source     LIVE or REPLAY     Run ID / controller / health
───────────────────────────────────────────────────────────────────────────
Lab instances │ Physical camera or scene             │ Current experiment
              │                                      │ Selected action
              │ station / sample selections          │ Prior tool feedback
              │                                      │ Measurement ledger
───────────────────────────────────────────────────────────────────────────
Decision → handling → instrument job → observation → diagnostic → conclusion
```

Use the rendered Isaac camera as the authoritative physical view. Add a schematic
floor plan for orientation. If a browser-rendered 3D scene is added, label it as a
state visualization until its transforms actually come from recorded or live
physics. Use metre units and shared sample/station identifiers across all views.

Clicking a station opens its device state, running job, interlocks and relevant
sample. Clicking a sample opens custody history and measurement history. The
robot card identifies navigation/manipulation mode and whether control uses exact
state, IK, a learned policy or visual observations.

### 3. Parallel rehearsal wall

Provide a wall of independent laboratory tiles with a prominent **Compare labs**
action. Each tile shows its own camera, configuration summary, run/world identity,
phase, controller, last observation and evidence timestamp. Selecting a tile
expands it without losing the others.

Useful differences to show: station spacing, declared aisle obstruction,
instrument availability, placement uncertainty and controller/rehearsal condition.
Only enable differences the selected backend actually implements and qualifies.

**Current evidence supports two complete process-isolated labs.** Sixteen native
Arena worlds and sixteen arm trajectories are separate component qualifications.
Do not render sixteen “live complete labs” from two feeds or replay tiles. Saved
episodes may fill a larger wall if every tile visibly says **Recorded** and carries
its own run ID. Show process parallelism and native batching as different modes.

Display measured wall time, overlap, GPU memory and completed workflows. GPU
claims should come from telemetry; do not animate a fabricated utilization chart.

### 4. Agent decisions and experimental evidence

For each decision show:

1. The goal and observations available before the action.
2. The exact selected tool/action and arguments, with controller/model identity.
3. Pending execution, then the actual feedback and newly released observations.
4. Consequences for sample custody, instrument jobs and measurement validity.

Use concise factual captions derived from events, such as “Agent requested support
inspection.” An authored explanation must be labeled as narration. Do not present
invented reasoning or a generated internal monologue as a model's recorded thought.
An optional decision-summary field must identify its actual source.

Keep evaluator truth in a separate human-review drawer. It must never enter the
agent-visible observation stream or appear as evidence the agent had beforehand.

### 5. Scientific consequence panel

The central panel should connect handling to the experimental conclusion:

- Mass, assay result, uncertainty/provenance and acquisition time or physics step.
- Fresh, stale, pending or rejected measurement status, with a plain-language reason.
- The metric used for the recommendation and its units.
- Which conclusions depend on the selected measurement.
- Operational completion and scientific validity as separate outcomes.

For the qualified reference recovery, show the observed change **7.529 g →
8.000 g**, and the corresponding **6.26% specific-energy overestimate** corrected
by physical diagnosis and remeasurement. Label this as a reference-controller
result in an authored case. Compute other runs' values from their own evidence.

After an intervention, immediately mark old dependent measurements stale. A fresh
value appears only when a new instrument job finishes. Never animate a reading
toward ground truth as though the device measured it.

The latest native Cosmos recovery attempts have not passed. Show failures clearly;
the interface must support a failed or abstained conclusion as a useful outcome.

### 6. Biology view

Retain the same mission, custody, job, observation and decision components. Replace
materials-specific plots with prepared-plate identity, plate map, controls,
readout provenance and repeat requests. Prepared plates are the independent
experimental units; rereading one plate is not an independent repeat.

Display the current repeat endpoint provider as **Unvalidated stochastic
surrogate**. Separate recorded source data from newly simulated preparations.
Show controls and fresh observations before scoring a recommendation. Do not
present the current physical plate handling as calibrated liquid handling or a
validated kinetic process model.

## Demo journeys

### Materials: challenge an apparent result

1. Choose a sourced materials mission and qualified three-station laboratory.
2. Watch preparation, robot transport and contact-based weighing.
3. Inspect the current recommendation and the observations supporting it.
4. Watch the selected controller accept, inspect, repair or abstain.
5. If repair occurs, follow the physical intervention, stale observations and fresh
   assay through to the conclusion.
6. Open independent scoring and replay the same evidence.

This journey works with a reference controller today. Model success is a recorded
outcome to evaluate, not a promised scene in the demo script.

### Rehearsal: compare independent laboratories

1. Open two actual qualified runs with distinct declared configurations.
2. Inspect failures and diagnostics in each independent world.
3. Show an agent revision only when a recorded agent actually proposed it.
4. Execute or replay a separate final episode; identify which rehearsal information
   was released to the agent and which final-world information remained private.
5. Show completion, validity, simulated time and inference/rehearsal cost.

Direct, additional-reasoning and rehearsal conditions should share the same visual
treatment. Current four-case final-controller results do not establish a rehearsal
advantage; the results page must reflect that.

### Biology: request a fresh preparation

Follow a plate through instrument handling and controls, then inspect whether the
agent requests a new preparation. Show distinct preparation IDs and stable rereads.
Separate agent decisions from reference repeat execution and label surrogate data.

## Live, replay and supervision contracts

- Every surface carries an explicit mode: **Live physics**, **Recorded physical
  execution**, **Measured replay fixture**, or **Schematic visualization**.
- Show physics time, wall time, frame age and decision index separately. Inference
  may hold the image while wall time continues. A held frame is not robot motion.
- Use per-world sequence numbers and run IDs to synchronize camera, actions and
  feedback. Feedback stays pending until its recorded completion point.
- Reconnect from a complete state snapshot and the last acknowledged sequence.
  Mark stale/disconnected feeds; do not replace them with a prerecorded camera.
- Playback supports pause, step, scrub, speed, next rejection, next diagnostic and
  next observation. Scrubbing never mutates a live episode.
- Human takeover changes controller provenance. Log it and label that episode as
  assisted. A human button must not be counted as an agent-selected recovery.
- A stop request requires backend acknowledgment. Distinguish requested, acknowledged
  and terminated states. Do not advertise pause/resume of physics until supported.
- A new episode must initialize physics, logical state, sample custody and jobs
  together. Preserve the prior episode's evidence.

Proposed supervisor/gateway work: validated launch configuration, queue admission
under the GPU lease, immutable run IDs, stop ownership, health/telemetry events,
physical episode initialization and a same-origin operator command channel.
These are integration tasks; the current viewer is chiefly an observer.

Suggested UI event envelope (a new adapter contract, not an existing API promise):

```json
{
  "schema_version": 1,
  "run_id": "immutable-run-id",
  "world_id": "world-0",
  "sequence": 42,
  "kind": "measurement_completed",
  "mode": "live_physics",
  "wall_time_utc": "2026-10-21T00:00:00Z",
  "physics_step": 12345,
  "controller": {"type": "reference", "model": null},
  "sample_id": "specimen",
  "job_id": "weigh-002",
  "visibility": "public",
  "payload": {}
}
```

Keep evaluator events on a separate channel. Include observation IDs and acquisition
steps in real measurement payloads; retain provider/source provenance in exports.

## Visual direction

Aim for a precise scientific control room with an expansive laboratory canvas:
dark charcoal/navy surfaces, warm specimen colors, restrained teal accents and
clear typography. Use amber for uncertain or stale evidence and red for failed
checks. Pair colors with text/icons. Avoid decorative fake terminal streams.

Use large camera views, legible measurements and a small number of strong status
signals. Keep raw JSON behind an evidence inspector. Use motion for real transitions
and playback progress; respect reduced-motion settings. Maintain keyboard access,
visible focus, readable contrast and a usable tablet layout.

A polished first screen should show a mission, a real laboratory view, two real
world tiles and a meaningful measurement timeline. Detail comes from inspectable
evidence rather than adding unsupported photorealism claims.

## Implementation order and acceptance

1. Build a presentation layer over existing read-only evidence: mission header,
   main camera, two-world wall, timeline and scientific consequence panel.
2. Connect actual live events and provenance; verify ordering, stale states and
   evidence exports against the backend reports.
3. Add configuration/launch and operator control only through a supervisor with
   real GPU ownership and physical initialization.
4. Reuse the components for biology and extend instance count as qualified backend
   capabilities become available.

Acceptance checks:

- A new visitor can identify the scientific question, selected controller and
  live/replay mode immediately.
- Progress, operational completion, monitored safety and scientific validity remain
  distinct. A successful endpoint cannot hide an earlier recorded violation.
- The weighing-bias example can be traced from physical state through released
  observation, decision, intervention and independent score.
- Two selected worlds have different identities and correctly bound frames/state;
  reconnecting or partial failure cannot swap their evidence.
- An invalid/stale measurement cannot appear scientifically accepted merely
  because the robot reached its destination.
- Failed model decisions, incomplete runs and disconnected feeds remain visible.
- No human action, reference action or evaluator label is attributed to an LLM.
- Every displayed number and result links to its actual run artifact.
- Live, replay and command paths are tested in the browser; physical control is
  separately qualified in Isaac.
- Source/configuration/run exports suffice to reproduce the selected qualified
  scenario with the runbook, subject to the recorded hardware/runtime limits.

Defer edited presentation video and paper-figure production. This guide describes
an interactive product surface; the recorded parallel-lab figure concept remains
future work.
