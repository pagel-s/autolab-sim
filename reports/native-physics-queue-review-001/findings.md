# Physics queue and retained-diagnostic review

Host generations and kernel lock were observed at **2026-10-24T07:07:40.481485+00:00**. Runtime evidence was retained again at **2026-10-24T07:11:52.884696+00:00**. This is a point-time report; it does not claim these processes are live whenever the file is later opened.

| Owner | Actual observed state | Evidence boundary |
|---|---|---|
|078 MPM matrix|Running half-timestep numerical case; PID2778519 owns the GPU FLOCK and appears in NVIDIA's compute-process list|Supervisor, barrier child, matrix coordinator and worker PID/start/argv/parent identities matched actual host records|
|079 MPM follow-on|Waiting on its declared priority owners|Its actual supervisor and child generations matched; no numerical child started|
|113 corrected contact acquisition|Queued on the GPU FLOCK|Coordinator2796324 is an actual kernel-lock waiter; zero protocol profiles completed|
|116 native boundary/reset/reward lifecycle|Worker process created, queued on the same GPU FLOCK|Worker2798462 is an actual waiter; no native lifecycle execution result exists|
|124 published-source full-room reference|Waiting on exact116 owner dependency|Coordinator2831525 is live; no source-workflow native worker or completed workflow exists|

During the five-second host observation the active numerical worker accumulated509 user CPU ticks and2 system ticks. Half-timestep row count stayed790 during that narrow interval; later retained telemetry increased to795. The worker is performing actual computation; a short interval without a new solver row alone is not evidence that it is hung. No ETA is inferred.

## Numerical progress

The baseline finished its960 steps through4.0 simulated seconds, with final recorded L-infinity residual9.7897e-8. That last residual does not describe the entire trajectory: **434 of960 reports reached5001 iterations**, and the largest recorded L-infinity residual was6.64913e-5 at1.50833s. The configured solver tolerance is1e-7. These are solver diagnostics, not a new retrospective acceptance criterion.

The half-timestep case had **795 retained reports**, through **1.656250s of4s**, with249 iteration-cap reports. Refined particles had not started at the host snapshot. The full refinement matrix remains unqualified.

A separate summation over the complete baseline frames reproduces its reported work and residual-height measurements. Elastic residual strain is−0.00397108, synthetic-plastic residual is0.13762466, and duplicate elastic peak reactions are6.667453N and6.662529N. The baseline's three declared recovery/separation/duplicate checks are individually satisfied. This is progress on a synthetic25%-compression MPM material test; it does not establish the full matrix, calibrated material fidelity or native-instrument integration. Its domain is distinct from the failed8%-strain zero-gravity FEM contact fixture.

## Review of the107 energy diagnosis

The earlier16-history reports were checked with a separate reports-only calculation: **220 checks passed**. This reopens the original source/hash bindings, recomputes sparse elastic energies through SVD invariants and constitutive volumes, recomputes work using separate summation, and reproduces all16 normal-field contact-work identities. This is a review of my own earlier calculation, not an external independent qualification. A separate researcher also read the equations and scope without finding a blocker.

The useful engineering observation remains: the retained original64/world0 gap is2.854779mJ and99.457% accumulates in the first contact-travel quarter. Geometric normal work on those same states already reproduces the captured work. Rest-energy convention, instantaneous contact/kinetic storage, simple external endpoint-quadrature variation and the small endpoint-law estimates do not explain that gap. Missing per-iteration/within-substep contact history prevents a force or causal qualification.

## Development recommendation

1. Complete the admitted corrected public acquisition113 and its separate reviewer121 before qualifying new elastic instrument outputs. Compare corrected channels on the same states and compare old/new trajectories separately: public notify can change effective solver history, so it is not solely an observer change.
2. Localize particle stationarity and force-work balance around first contact using the retained107 endpoint states, while distinguishing a declared-law endpoint reconstruction from actual per-iteration solver residuals. This is the next reports-only diagnostic; a large localized endpoint discrepancy would motivate a declared convergence/conditioning experiment, not lowering the scientific gates.
3. Keep122's separately declared finite-candidate geometry/contact domain and fresh123 full-room physics qualification contingent on actual force/numerical evidence. Construction/mass checks alone cannot qualify them. Treat the source-backed124 full-room path as a separate historical-data workflow, never a substitute for fresh deformation qualification.
4. When the MPM matrix finishes, run its exact declared refinement checks and independent evidence assessment before presenting its elastic/plastic separation as qualified. Retain solver iteration telemetry and bounded runtime costs; do not infer convergence from its final baseline line.

No jobs were stopped, reprioritized or altered. No application/test/source inputs changed, no new simulation or GPU/model job ran, and no force, protocol, full-lab or empirical-fidelity qualification was added.
