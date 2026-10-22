# Native parallel mobile laboratories

This is the native Isaac Lab implementation path for the hackathon. It runs
multiple three-station mobile labs in **one GPU PhysX scene and one process**.
It is distinct from the previously qualified pair of process-isolated labs and
from the existing Arena balance fixture. It is not yet a full Arena task adapter.

For the newer independently resettable scientific episodes, use the
[protocol 2 guide](native-scientific-sessions.md). Two complete mobile/Gym labs
passed 74 checks over four episodes, including both resets while a sibling was
active. The actual upstream Arena PolicyBase interface passed a separate native
fixture. Two local 14B contexts completed their mobile workflows with one valid
and one invalid conclusion; reliable scientific diagnosis remains open.

## Physical execution and current qualification

Each world has a floating differential-drive platform, mounted Franka, physical
parallel fingers, stabilizer feet, specimen, preparation station, split load pad,
independently actuated support and archive station. Navigation uses exact odometry;
manipulation uses differential IK and arm-only gravity compensation. No sample weld
or pose injection is used for handling. Root/sample writes are used at episode
initialization and in the explicitly recorded episode-boundary reset probe.

Qualification proceeds through scene loading, wheel traction, physical pickup,
complete workflow and an independent audit. A scene or pickup pass is not a
complete-laboratory pass. Runtime failures and earlier source snapshots are kept.

- Two native worlds passed bilateral contact pickup and measured 100 mm lifts:
  [pickup 003](../reports/native-labs-pickup-003/qualification.json).
- Native wheel traction was diagnosed and corrected physically:
  [drive 003](../reports/native-labs-drive-003/qualification.json).
- [Four complete nonlinear workflows](../reports/native-labs-operator-377890044d0f/qualification.json)
  passed in one native GPU scene, including both physical transfers, diagnosis,
  fresh weighing, instrument jobs and an independent-world reset probe. The
  [independent audit](../reports/native-labs-operator-377890044d0f/native-audit.json)
  passed. Exact-state reference skills remain in use.
- Four robots passed actual measurement-station pickup, secured transport,
  heading-first archive docking and supported deposit with zero monitored
  workstation contacts: [archive probe](../reports/native-labs-archive-001/qualification.json).
- The current staging-alignment controller also passed all four archive
  transfers: [probe 002](../reports/native-labs-archive-002/qualification.json).
  It physically corrected lateral alignment before advancing. Its bounded
  retreat/retry branch has software coverage but was not triggered in this probe.
- Four native balance fixtures passed physical support withdrawal and fresh
  contact weighing, with distinct loads dispatched in two GPU microbatches:
  [balance 001](../reports/native-labs-balance-001/qualification.json).

The original rigid wheel/caster coplanarity left the driven wheels unloaded in
native GPU contact. The native backend uses a documented **102 mm wheel radius**
with a 100 mm nominal axle height, retaining caster pitch support. The correction
is configured in [native-mobile-backend.json](../configs/facilities/native-mobile-backend.json).
Drive 003 measured wheel load and about 0.32 m of wheel-driven displacement over
four simulated seconds. It does not establish arbitrary terrain performance.

The pan now supports the specimen's centre of mass with 10 mm margin while its
outer strip can still rest on the external support. That support starts 0.2 mm
above the pan. The earlier centre-on-edge geometry tipped the specimen off during
withdrawal; its refused assay is retained in workflow attempt 002. These are
explicit engineering fixture dimensions, not a fit to experimental hardware.

## Launch and inspect

Use the existing pinned `vendor/IsaacLab-Arena` installation. Run from repository
root and choose a fresh output directory. The GPU lease prevents overlap with
owned model/simulator jobs. First camera startup may compile RTX shaders.

```bash
flock -x reports/.lab-gpu-owner.lock env OMNI_KIT_ACCEPT_EULA=yes \
  vendor/IsaacLab-Arena/.venv/bin/python scripts/qualify_native_labs.py \
  --num-envs 2 --stage workflow --start-docked --cameras \
  --output reports/native-labs-my-run

python3 scripts/audit_native_labs.py reports/native-labs-my-run

python3 scripts/serve_research.py --port 8788 --operator
```

Open `http://127.0.0.1:8788/?view=nativeLabs` and select the run. The observer reads
actual camera snapshots, command queues, physical handoffs, mass acquisitions,
instrument jobs and evaluator results. It is not a synthetic animation or video
generator. Snapshots update periodically; an unfinalized directory does not prove
that its process is still alive. Agent and operator/report boundaries remain
separate. Default mode is read-only. `--operator` enables validated experiment
presets and owned stop controls, not arbitrary shell commands. The physical worker
survives observer restarts and retains its own GPU lease. A requested missing run
stays visibly unavailable instead of showing another laboratory's results.

The preferred accepted run is `reports/native-labs-operator-377890044d0f`.
Its numerical provider is reduced uniaxial neo-Hookean elasticity at −100 to
−400 N. Constitutive verification does not establish empirical material fidelity.

## Live scientific control — complete reference workflow qualified

`--control-port 8794` replaces the fixed scientific plan with independent public
channels. Each world waits at the instrument boundary, publishes released sensor
events and accepts one versioned action. Physics and other worlds continue.
No true mass, evaluator score, private fixture parameters or other-world results
are supplied. Example commands come from the same syntax as scientific plans.

```bash
python3 scripts/run_native_controlled.py --num-envs 4 --stage balance --cameras \
  --output reports/native-live-control-fixtures-my-run

# Run only after the fixture interface qualifies. This is a full physical run.
python3 scripts/run_native_controlled.py --num-envs 4 --stage workflow --cameras \
  --output reports/native-live-control-workflow-my-run
```

The [four-world fixture qualification](../reports/native-live-control-fixtures-001/qualification.json)
passed with an independent audit. The [complete heterogeneous-support workflow](../reports/native-live-control-workflow-001/control-audit.json)
passed four worlds and 53 independent audit checks, including actual public
contexts, command delivery and reset isolation.

This harness starts four separate public-only reference controllers. Their
decisions depend on their own measured external support and distinct assay loads;
requests/responses and exact command histories are retained. A fatal physical or
command-precondition failure can still stop the shared qualification; arbitrary
fault isolation remains open. Repeated asynchronous resets are qualified through
protocol 2, rather than this legacy protocol-1 launcher. This reference result
does not establish learned manipulation or a complete Arena manager task. Runtime status
and accepted artifacts are maintained in the overall tracker.

`--start-docked` omits initial travel to preparation. Physical navigation between
preparation, measurement and archive remains included. Omit it to exercise the
initial route too. `--stage scene`, `--stage drive` and `--stage pickup` are debugging
checks; their reports explicitly do not qualify the complete workflow.

`--stage archive --start-docked` is a partial probe initialized at the measurement
station. It cannot qualify preparation transfer, science or complete-lab reset.
The heading-first final approach prevents chasing small lateral errors through
large turns beside the workstation. Full attempt 006's archive contact remains
recorded as a failure with unchanged contact limits.

The balance acquisition gate checks released custody, observed position motion
at 30 Hz and a contiguous 15-reading force window with at most 2% force span.
Raw solver velocities remain recorded. Attempt 005 retained a residual solver
velocity despite a fixed observed pose; turning off sleep did not resolve it.
Motion and force stability do not establish unbiased loading; external support
can still produce a stable, scientifically invalid mass.

## Template and extensibility

The geometry template comes from the existing authored mobile lab. Exporting it
does not qualify a new physics backend. To rebuild it:

```bash
flock -x reports/.lab-gpu-owner.lock env OMNI_KIT_ACCEPT_EULA=yes \
  vendor/IsaacLab/.venv/bin/python scripts/qualify_mobile_base.py \
  --arm --dock --pickup --scientific-process --facility-scheduler \
  --measurement-diagnostic \
  --station-network configs/facilities/materials.physical-network-archive.json \
  --config benchmarks/mobile-manipulation-v1.json \
  --export-native-template --output reports/native-lab-new-template
```

Pass the new `.usdc` using `--template`. Geometry and control source hashes are
recorded. The native support is an independently driven kinematic rigid body;
the specimen remains dynamic. Changing dimensions, layouts or port positions
requires fresh physical qualification. Arbitrary layouts are not automatically
supported. The current reference runner uses the authored three-station topology.

The independent instrument queue supports bounded asynchronous GPU microbatches,
per-world job ownership and reset epochs. A slow lab need not block another lab's
instrument. Physical loading remains a caller-side prerequisite. Numerical
results use replaceable linear or reduced nonlinear axial providers, not fracture
or empirical validation. Typed Gym clients, independent resets and an upstream
Arena policy interface now have the separate qualifications linked above. Reliable
model science, full mobile Arena manager/runner integration, broader layouts and
controlled scale/throughput qualification remain additional development gates.

## Eight complete live-controlled laboratories

[Scale qualification 003](../reports/native-live-control-scale-003/control-audit.json)
passed **97 independent checks**: eight complete preparation → measurement → archive
workflows, eight scientifically valid accepted results, zero monitored
robot/workstation contacts and the bounded world-0 reset probe. The controllers
are separate public-only references, not eight successful LLMs.

World 3 reproduced the preceding run's unstable weighing: a 3.35% force-window
span exceeded the unchanged 2% limit. This time the instrument returned refusal
to its controller. Inspection, physical support withdrawal and a fresh 8.000 g
acquisition followed. The refused attempt produced no current mass; the simulator
inserted no recovery command. Other labs advanced and every archive handoff
completed. The unsuccessful scale run remains in `native-live-control-scale-002`.

```bash
python3 scripts/run_native_controlled.py --num-envs 8 --stage workflow --cameras \
  --physical-cases configs/experiments/native-eight-fixtures.json \
  --output reports/native-live-control-eight-my-run
python3 scripts/audit_native_controlled.py reports/native-live-control-eight-my-run
```

This live-feedback profile is CLI-launched; the browser's raw reference presets
are separate configurations. New layouts or larger batches still need qualification.
The recorded workflow took 1115.7 seconds after startup/initial settling, including
camera and evidence IO. Eight bounded GPU samples observed at most 6143 MiB total
device use, including other GPU users. These are execution observations, not a
controlled speed comparison, per-process memory claim or whole-run peak.
