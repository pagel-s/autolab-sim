# GPU contact qualification

2026-10-20, RTX 4080 16 GB, installed Isaac Sim 6.2 runtime. This tests GPU PhysX
rigid contact fixtures, independent actuator interventions, measurement validity
and observed batch throughput. It is not an Arena adapter, a robot policy,
parallel LLM inference or a fluid/solid-process solver.

`python scripts/qualify_gpu_contact.py --count N` must run in the pinned Isaac
environment, with N equal to 1, 8 or 32. Each run writes a unique report under
`reports/gpu-contact/`. Use the same Isaac invocation as the research console.
GPU dynamics and GPU broadphase are explicitly enabled and queried back; the
world uses torch tensors on cuda:0.

| Fixtures | Measured wall time, 2,160 world steps | Aggregate fixture-steps/s | Result |
|---:|---:|---:|---|
| 1 | 1.872 s | 1,154 | Passed |
| 8 | 2.949 s | 5,859 | Passed |
| 32 | 3.636 s | 19,010 | Passed |

One run per batch size; these are exploratory measurements, not uncertainty
estimates. Timing includes physics stepping and tensor force extraction, excludes
application startup, rendering and model inference, and includes first-phase
warm-up. GPU free/total memory is recorded, not attributed solely to the simulator.

The test settles all shared supports, withdraws only fixture 0's support and checks
that other fixtures retain load sharing, then withdraws every support and checks
restored 8 g readings. Total support force must match weight. Success means those
specific assertions passed, not that arbitrary worlds can be independently reset.

The initial static-support attempt failed: USD static-object movement did not
update the GPU physics state as required. A kinematic rigid-body actuator solved
this. The failed report is retained. This is why scene edits alone do not establish
physical interventions.

Remaining: connect batches to independent rehearsal rollouts with resettable
state and per-rollout budgets; repeat timing and memory measurements; integrate
through an actual pinned Arena task/evaluator API. Existing CPU fixture and GPU
fixture load partitions differ, although both conserve weight and recover it after
withdrawal. Do not interchange their measurements as identical trajectories.


## Live rehearsal interface (2026-10-20)

`labenv.gpu_rehearsal.GPUContactRehearsal` now executes the existing bounded
`run(plan)` diagnostic interface using GPU PhysX. Construct it after SimulationApp
startup in a separate process from final evaluation worlds. It supports up to 32
development fixtures; the rehearsal API itself is physically qualified with four.
The earlier 32-fixture benchmark is not evidence of 32-case rehearsal resets.

`qualify_gpu_rehearsal.py` checks invalid-plan rejection without budget consumption,
three fresh batches, valid recovery, repeatable initial readings, exhausted-budget
rejection and absence of private truth/quality in public tool results. The batch
uses two offsets crossed with shared/clear support. The final qualification report
is `reports/gpu-rehearsal/20261020T161038096548Z/results.json` (7,200 world steps).

A torch/numpy reset mismatch was corrected. An intermediate run passed outcome
checks but warned that individual velocity setters were unsupported by the GPU
pipeline. The final implementation uses the batched six-component velocity setter
and reads velocities back to verify reset. All reports are retained.

The class is not yet wired into the materials LLM runner: those agents continue to
use measured development replay. Running a second Isaac application alongside the
live viewer stalled startup on this machine; sequential GPU ownership worked.
Keep the live console stopped while running these experiments until concurrent
runtime behavior is qualified. No Arena compatibility claim is made.
