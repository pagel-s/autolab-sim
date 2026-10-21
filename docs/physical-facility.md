# Physical workstation networks

Development priority: environment features and physical integration. Agent
comparisons are secondary; reference-policy runs validate new mechanics first.

The new `--station-network` option extends the qualified mobile robot into a
single persistent Isaac world containing separate preparation and measurement
workstations. Station geometry, docking positions, sample frames and the transfer
route are declared in `configs/facilities/materials.physical-network.json`.

```bash
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python \
  scripts/qualify_mobile_base.py --arm --dock --pickup --scientific-process \
  --config benchmarks/mobile-manipulation-v1.json \
  --station-network configs/facilities/materials.physical-network.json \
  --output reports/physical-facility-transfer-UNIQUE
```

Use the GPU lease for standalone runs; only the guarded parallel coordinator should launch concurrent Isaac applications. The first development
qualification is `reports/physical-facility-transfer-001/`; inspect its final
`qualification.json`, not just its process exit code. Native simulator shutdown
can conceal a Python error.

Execution sequence:

1. Drive from origin to preparation and deploy physical stabilizer feet.
2. Establish bilateral finger contact and verify measured specimen lift.
3. Retract the arm over the mobile platform, keeping the physical grasp.
4. Retract the feet, reverse straight out of the dock, then follow the transfer route.
5. Monitor specimen retention and contacts with every workstation during transit.
6. Dock at measurement, deploy supports and release onto the destination pad.
7. Verify deposit position and pad support; measure mass and invoke the bounded elastic assay.

No specimen pose reset or grasp weld is introduced during transfer. The base is
wheel-driven. Manipulation uses privileged IK and navigation uses exact simulator
odometry; this is not perception-based docking or general obstacle planning.
The schema checks coordinates, unique stations, route endpoint and the initial
reverse-undock segment. Passing those checks does not establish route feasibility.

Original qualification boundary: two stations and one declared transfer. The sequential extension below is now qualified for its declared layout. The scheduler and two process-isolated complete laboratories are now qualified
for the layouts described below; arbitrary layouts still need qualification.

## Qualified development evidence

Both `physical-facility-transfer-001` (2.001 m specimen transit) and
`physical-facility-transfer-002` (2.501 m transit) passed. Deposit errors were
4.30 mm and 2.81 mm; both contact measurements and elastic assays were valid.
No workstation obstacle contact was detected on either nominal route.

The second run uses `materials.physical-network-wide.json`. The negative fixture
`materials.physical-network-blocked.json` places another workbench in the route.
`physical-facility-blocked-001` terminated on measured obstacle contact, as
expected. Its failed qualification is preserved; detection is not avoidance.

The aggregate qualification is
`reports/physical-facility-development-001/qualification.json`.
All three runs snapshot the same executed runner source. Software regression:
157 passing tests in `reports/physical-facility-software-001/`.

## Sequential preparation → measurement → archive development

`materials.physical-network-archive.json` extends the same schema with
`subsequent_transfers`. Each transfer must start at the preceding destination;
each route must reverse straight out of its source dock and finish at its own
specified destination dock. All destinations receive separate physical support
pads and contact filters. The robot re-grasps the measured specimen, verifies
bilateral contact and lift, and carries it to the archive without a scene reset.

Use the command above with the archive configuration and a unique output directory.
After completion, independently check the recorded custody and sensor evidence:

```bash
python3 scripts/audit_physical_handoffs.py reports/physical-facility-archive-001
```

The audit checks ordered handoffs, positive bilateral grasp forces, measured lift,
deposit error and support force at every destination, final custody, obstacle
contact, and a settled, released weighing observation recorded between delivery
to measurement and the next pickup. It also checks the executed runner snapshot
hash. It is an evidence-consistency audit, not an independent physics replay.

This increment adds continuous sequential physical transfers. It does **not** yet
make the facility scheduler dispatch those primitives, qualify arbitrary routes,
or demonstrate an agent choosing the sequence. Those remain separate acceptance
criteria. The elastic assay remains the bounded numerical axial solver; the
specimen is not undergoing a resolved deformable compression test.


Qualification `physical-facility-archive-001` passed on 2026-10-21. Both physical
transfers completed (2.001 m and 2.009 m start-to-end specimen displacement).
Measurement deposit error was 4.30 mm; archive deposit error was 2.18 mm.
The second grasp lifted the specimen 107.25 mm. Archive support measured
0.078480 N; peak detected workstation contact was zero. Contact weighing and the
bounded elastic assay passed, as did the independent handoff audit. Final dock
error was 4.36 mm and 0.985 degrees: within the declared 5 mm / 1 degree limits,
but with little angular margin. This is one successful three-station run, not a
robustness estimate. Software regression: 166 tests passed.

The local viewer at `http://127.0.0.1:8785/` links directly to the raw execution
replay and handoff audit. No presentation video was produced.

## Live scheduler dispatch (development)

`--facility-scheduler` connects `Facility` and its generic reference scheduler to
actual physical pick, secure, navigate, dock, retrieve and place callbacks. It is
not a conversion of a completed physics trace into scheduler actions. The bounded
configuration is generated from the physical network, and the scheduler's graph
route must exactly match the route executed by the mobile controller. Unsupported
routes and unbound specimens fail closed.

Transport storage is explicitly `secured_grasp`; this does not assert a tray
handoff. Live providers acquire at job completion while handling is locked.
Reading a completed job retrieves that captured observation, even if the sample
has subsequently moved. Physical acquisition failure leaves the step incomplete.
The scheduler's abstract process clock is not the physics clock. Identification
uses the known simulator sample ID, not barcode perception. Initial navigation to
preparation remains the qualified initialization route, before scheduler dispatch.

```bash
flock -n reports/.lab-gpu-owner.lock env OMNI_KIT_ACCEPT_EULA=yes \
  vendor/IsaacLab/.venv/bin/python scripts/qualify_mobile_base.py \
  --arm --dock --pickup --scientific-process --facility-scheduler \
  --config benchmarks/mobile-manipulation-v1.json \
  --station-network configs/facilities/materials.physical-network-archive.json \
  --output reports/physical-scheduler-UNIQUE
```

`Facility.report().mobile_physics_validated` remains false by design: logical
completion alone cannot certify physics. Inspect the enclosing physical
`qualification.json` and `handoff-audit.json` alongside `scheduler-report.json`.
A scheduler success with a failed physics qualification is not accepted.

## Obstructed-aisle planning (development)

`--plan-transfers` uses declared obstacle geometry to plan each transit section
with a conservative 0.65 m inflated footprint. Straight undocking and final dock
approach remain authored, separately qualified corridors. The planner cannot
certify those corridors or replace runtime contact monitoring. It does not use
camera perception and is not online recovery from a newly observed obstacle.

Use `materials.physical-network-detour.json` with the scheduler command and
`--plan-transfers`. The extra workbench obstructs the nominal transfer aisle.
The resolved configuration records both nominal and planned routes. CPU tests
check clear segments, blocked endpoints, no-route termination and scheduler route
binding; physical qualification is a separate requirement.

## Concurrent complete laboratories (development)

The two-world coordinator runs complete scheduler workflows in **separate Isaac
processes**, sharing the GPU under one ownership lease. This is not native Arena
world batching and does not assert GPU PhysX. Each process owns its physics scene,
sample, jobs and evidence directory; rendering and the bounded Warp assay use the
GPU. The preflight reserves 4 GiB per lab plus 1 GiB headroom, based on measured
single-process residency of approximately 2.3 GiB on this host. Runtime memory is
monitored and the coordinator stops only its own child process groups if the
reserve is exhausted or the run times out. It cannot certify other GPUs' capacity.

```bash
python3 scripts/qualify_parallel_facilities.py \
  --suite configs/facilities/parallel-validation.json \
  --output reports/parallel-facilities-UNIQUE
```

This command waits for the existing GPU owner. The suite contains the nominal
three-station lab and the obstructed-aisle variant. Acceptance requires two
successful physical runs, two successful scheduler runs, independent handoff
checks, matching executed-source hashes and overlapping process lifetimes.
Reported throughput includes startup, rendering, physical execution and shutdown;
there is no assumed speedup. Frame-update timestamps and VRAM samples are retained.
The observer can display both actual laboratory cameras together. No rendered
paper figure or presentation video is created.


The nominal scheduler qualification `physical-scheduler-002` passed, including
an actual failed-dock recovery (1.012° → 0.320°). Its final dock error is 2.61 mm
and archive deposit error 2.80 mm. The earlier failed trial remains in
`physical-scheduler-001`. Detour qualification `physical-scheduler-detour-002`
also passed, with zero detected obstacle contact and 2.53 mm archive deposit
error. Both independent handoff audits pass. This does not establish robustness
across arbitrary layouts or sensor noise.

Each parallel suite entry names its standalone `qualification` artifact. The
coordinator requires the resolved layout and handoff audit to match before
launching. Inputs are snapshotted, control-source hashes are checked before and
after execution, and child processes inherit the GPU lease descriptor.


Concurrent qualification `parallel-facilities-001` passed both complete workflows:
537.01 seconds including startup/shutdown, 494.59 seconds overlapping process
lifetimes, 326.98 aggregate physics steps/second, and 5,459 MiB peak total GPU
usage. Each world passed physical execution, scheduler completion, source checks
and its handoff audit. A separate process failed to acquire the GPU lease during
execution, as required. No speedup over a matched sequential benchmark is claimed.

## External agent control (physically qualified)

Add `--facility-api-port 8791` to the scheduler command. After the physical
initialization route to preparation, the simulator exposes only loopback tools:

- `GET /observe`: current public state and capabilities.
- `GET /actions`: the actual facility action schema.
- `POST /step`: one schema-valid action as JSON; the response follows actual
  physical completion and includes updated observations and acceptance feedback.

The tool server runs on the simulator's owning thread. It has no evaluator or
file route. Browser-origin POST requests are rejected. `/reset` is disabled:
start a fresh simulator process for a new physical episode, rather than resetting
logical custody while the specimen remains elsewhere. Idle sessions close after
900 seconds by default; adjust `--facility-api-idle-timeout` if needed. The service
closes when the workflow succeeds or terminates. The observer remains available.

A separate engineering reference client can drive exactly these tools:

```bash
python3 scripts/run_remote_facility.py --url http://127.0.0.1:8791   --output reports/YOUR-RUN/client-transcript.json
```

This client is not an LLM. An external agent can use the same observation/action
interface. `physical-api-001` is the end-to-end qualification artifact; protocol
unit tests alone are not physical acceptance evidence.

Simulation advances during physical actions. Agent thinking/HTTP idle time is not
silently added to simulated laboratory time. The viewer records controller
provenance and control-service status, without presenting a reference policy as
LLM reasoning.


`physical-api-001` passed the real physical workflow and handoff audit through
27 externally submitted HTTP actions. Its source-snapshotted reference client
used no direct simulator access; the client action list exactly matches the
physical scheduler trace. All 188 software tests pass. The combined evidence
audit passes 20/20 checks:

```bash
python3 scripts/audit_physical_integration.py   --output reports/physical-facility-integration-001/qualification.json
```

This accepts the bounded scheduler/recovery/detour/concurrent/API integration.
It does not close native GPU world batching, useful Cosmos diagnosis, fresh
independent biological observations or mobile scientific reweighing experiments.

## Scientific recovery extension (qualification in progress)

Add `--measurement-diagnostic` to a scheduler run to instantiate a separate
support sharing the specimen load with the balance. The reference controller
requests `diagnose_measurement`, then `repair_measurement` if the contact sensor
reports external support. Repair physically slides the support away, invalidates
old mass and dependent jobs, and requires fresh weighing/assay before archive.
The original measurements remain in the trace as superseded evidence.

`python3 scripts/qualify_visual_mobile.py --output reports/UNIQUE` owns one GPU
lease across native Cosmos and Isaac. The model sees actual camera images and
chooses inspection, repair, acceptance or abstention. Routing remains scripted;
the physical evaluator independently judges the resulting mass and assay.
No correct answer is substituted for a model failure.

`flock reports/.lab-gpu-owner.lock env OMNI_KIT_ACCEPT_EULA=yes
vendor/IsaacLab/.venv/bin/python scripts/qualify_biology_repeats.py --output
reports/UNIQUE --repeats 2` executes a source plate and fresh prepared-plate
physical episodes. The new endpoint values come from an explicitly unvalidated
source-conditioned stochastic surrogate. Rereads remain stable; new preparation
identities generate new draws. This closes a simulation mechanism, not an
experimental-validation claim. Final JSON reports are authoritative.

To drive the diagnostic workflow through the public API, start a new physical
runner with `--measurement-diagnostic --facility-api-port 8791` in addition to
`--facility-scheduler`. In another terminal:

```bash
python3 scripts/run_remote_facility.py --url http://127.0.0.1:8791 \
  --diagnostics --output reports/UNIQUE/client-transcript.json
```

The reference client uses the same `diagnose_measurement` and `repair_measurement`
actions exposed to an external agent. This CLI option has software coverage;
the original external-control qualification and new diagnostic physical
qualification are separate evidence, not a new combined HTTP recovery run.

The first native visual diagnostic run accepted a biased mass. The next run uses
explicit native reasoning with a 1,536-token cap, parsed final JSON and no choice
substitution. Both attempts remain in the evidence; this is development, not a
controlled model comparison.

For separate controllers in parallel physical worlds:

```bash
python3 scripts/qualify_parallel_facilities.py \
  --suite configs/facilities/parallel-diagnostic-validation.json \
  --control-port-base 8793 --output reports/UNIQUE
```

The coordinator starts independent clients on ports 8793 and 8794, compares every
client action with its world's physical trace, and checks that both complete.
These are reference clients demonstrating the external-agent boundary; they are
not an LLM comparison. Only the coordinator holds the GPU lease, inherited by its
owned child processes. Avoid changing runtime source while qualification runs.
