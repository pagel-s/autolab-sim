# Scientific control room

The read-only human console connects the furnished native rooms, experimental
program, public observations, robot articulation and material instrument states.
It implements the central observer view from the [frontend guide](frontend-demo-guideline.md).
It does not start physics, inference, device commands or new experiments.

Open the [current model request](http://127.0.0.1:8797/) or
[completed four-room evidence](http://127.0.0.1:8797/?run=native-room-probe-transfer-003).
The existing 8788 observer remains separate and available. Service version 002
uses an owned CPU server; the browser renders geometry only when its view changes.

## What to inspect

1. Select an execution, physical phase and laboratory. The compact and distributed
   rooms are different frozen configurations, with BCC and Schwarz-P specimens.
2. Orbit the full room or focus the instrument. Cabinets remain visible; the wall
   checkbox changes the inspection view. Configured furniture is not a claim that
   every instrument has a connected process.
3. Select a program node. Commands and branches show authored syntax alongside
   actual journal events. A delivered request can still have a refused device
   result. The journal slider changes the observation boundary; it does not
   silently move the robot or change the terminal evaluation.
4. In a completed run, play or scrub exact recorded articulated poses. These are
   discrete samples, without interpolation or synthesized motion. Pausing pins
   that sample across evidence refreshes. **Whole laboratory** or **Instrument**
   returns to the latest observed pose.
5. Select **Inside material** and scrub the six applied native snapshots. Each
   retains its mesh, crosshead, force, height, strain energy and matching PNG.
   The robot is hidden during this inspection because its clock is separate.
6. Compare operational completion, scientific validity and the declared contact
   monitor. Open the linked original records and independent assessments.

The current fresh-rehearsal campaign has an actual local-model tool request,
independently reviewed against two recorded inference calls. Its physical phase
is queued. The view therefore shows its configured room and authored graph, with
no invented robot, measurement, image or result. The explanation is the model's
stated rationale, not a verified diagnosis or private chain of thought.

The completed 14B example is explicitly a **recorded fixed procedure**, visualized
as a graph of its original seven commands. All four operations archived, while
two scientific conclusions were invalid. In laboratory 1 the current balance
reading is approximately 3.252 g and the separately requested external support
sensor reports approximately 0.05393 N. The view retains those observations; it
does not correct the mass or treat freshness as accuracy. Laboratory 2 has its
own readings and valid outcome. This example does not establish rehearsal benefit.

## Start and inspect the service

First check whether the intended service is already present:

```bash
curl http://127.0.0.1:8797/health
```

Use fresh output directories for an intentional new service version:

```bash
vendor/IsaacLab/.venv/bin/python scripts/run_owned_command.py \
  --output reports/my-program-observer-owner/command -- \
  vendor/IsaacLab/.venv/bin/python scripts/serve_program_observer.py \
  --port 8797 --output reports/my-program-observer
```

The current detached launch is recorded in
`reports/program-observer-owned-002/launch.json`. Verify its exact PID, start ticks
and command against the host before signalling it. A saved `running` field is
not a liveness check; an observation timeout is not permission to restart.
Retire a source-captured service before editing its code. Version 001's deliberate
QA retirement and unchanged-source shutdown are preserved.

All routes are read-only GETs. POST, PUT and DELETE return 405; requests require
the loopback host. The evidence route permits owned report JSON/PNG files and
rejects changed supplied digests with 409. This is a human observer, not an agent
observation endpoint: do not expose its evaluation records or native poses to the
scientific planner. It is not a remote authenticated operator service.

## Verification and limits

Software qualifications 144/145 passed **752 tests**; final qualification 146,
including the biological shutdown repair, passed **755 tests** with unchanged captured sources,
no failures, errors or skips. Thirteen new Python tests include HTTP boundary,
actual negative evidence, stale/missing values, cross-world job rejection and
six JavaScript evidence checks. Browser inspection covered desktop and phone
layouts, room selection, node/refusal inspection, journal boundaries, paused
pose replay and material/camera readbacks across refresh. At 390 px viewport
width the content did not overflow horizontally.

The independent `scripts/audit_program_observer.py` review reconstructs all
displayed room object transforms from USD, every recorded robot pose from the
own-world trajectory, public journals from actual client records, scientific
outcomes from the original independent assessment, and each material state from
native readbacks and its solver trace. It also checks exact server process
generations and captures the HTTP responses. Reviews 001/002 passed **105 checks each**;
their source and compressed captures are preserved. Review 002 also freezes
mutable planning and service inputs. Reviews are observations at
their recorded times, not claims about later decisions or queue completion.

These are evidence-correspondence checks. They do not close numerical MPM,
empirical material/biology fidelity, useful Cosmos recovery, autonomous scientific
revision, independent parallel reasoning or native Arena manager registration.
The mesh describes bounded synthetic nonlinear elasticity; rigid handling and the
deformable instrument process remain separate. The 1 N contact threshold covers
declared robot/workstation contacts, not all laboratory hazards. No presentation
video or paper figure is generated by this feature.
