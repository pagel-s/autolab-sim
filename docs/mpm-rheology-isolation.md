# Controlled rheology-solver diagnosis for MPM

## Completed nine-case diagnostic, 23 October

All nine complete loading/unloading/settling workers in
`reports/mpm-rheology-isolation-001` finished under the captured sources and
unchanged SDK. The independent assessment passed **320 execution/evidence
checks**. Only **`gs` passed all five predeclared isolation comparisons**, including
the original load-present checks and unchanged 2% limits.

| Solver | Duplicate-world peak-force difference | Changed-neighbour peak-force difference in unchanged world 2 | Complete isolation controls |
| --- | ---: | ---: | --- |
| `gs-batched` | 27.814% | 7.981% | Failed |
| `gs` | 1.619% | 0.205% | Passed |
| `jacobi` | 0.0056% | 16.793% | Failed |

The work and residual-height comparisons remain separate in
`independent-assessment.json`; favourable peak-force numbers alone do not define
the pass. This result identifies a useful solver intervention for further
qualification. It does **not** establish a root cause, timestep/particle
convergence, calibrated plasticity, energy-dissipation accuracy or native-room
coupling. The producer and auditor both retain `numerically_qualified: false`.
The next numerical work should predeclare refinement controls for `gs`, preserve
the failing alternatives and keep the bounded native elastic instrument separate.

That next matrix is now frozen in `reports/mpm-gs-refinement-001`, owned supervisor
042, after exact biology owner 040. `scripts/run_mpm_gs_refinement.py` captures the
sole-passing-solver evidence, application and SDK bytes, material assumptions and
original matrix limits before waiting. Its three three-world cases use baseline
2.5 mm packing at 1/240 s, the same packing at 1/480 s, and 1.667 mm packing at
1/240 s. All use GS/PIC/pic8 and 1,000 iterations. The independent raw-state
matrix auditor decides acceptance; a producer pass or zero exit alone cannot.
The worker watches its owning parent before entering the legacy numerical CLI.
**This new matrix is queued, not numerically qualified or integrated in a room.**

Updated 23 October 2026. MPM remains **numerically unqualified**, empirically
unvalidated and separate from the integrated furnished-room instrument. The room
instrument uses the bounded 3D Neo-Hookean elastic/contact provider.

## What the retained failure tells us

The completed coordinate/isolation probe passed 59 of 70 controls. Identical
elastic specimens differed by 27.8% in peak force at coincident coordinates,
against the original 2% limit. Perturbing only the middle world's material changed
the third world's peak by 8.0%, while the first world remained approximately
unchanged. Moving the coordinates together did not restore isolation.

`reports/mpm-divergence-localization-001` independently reads the original traces
and state captures. World 0 and world 2 have identical recorded material values.
Their captured positions, stress, elastic strain and parcel gradients are exactly
equal at steps 0, 120 and 240 (0, 0.5 and 1 second). The first recorded upper-force
difference above 1e-6 N occurs at step 277 / 1.154167 seconds: 1.316590 versus
1.316151 N. The onset-localization tolerance is diagnostic only; it does not
replace an acceptance threshold. This does **not** establish a root cause.

## Frozen GPU comparison

Three SDK-supported numerical solvers are compared: `gs-batched`, `gs`, `jacobi`.
Each executes the same three controls in a fresh owned process:

| Control per solver | Worlds | Purpose |
| --- | ---: | --- |
| Single elastic | 1 | Independent reference response |
| Elastic / plastic / identical elastic | 3 | Duplicate response within the batch |
| Same batch, middle material perturbed | 3 | Check unchanged neighbors against an independent material intervention |

All **nine cases** are frozen before GPU execution. Every case retains the
original 2.5 mm particle pitch, 1/240 s timestep, full four-second loading/
unloading/settling cycle, PIC integration, `pic8` contact, 1000 iterations, 1e-7
solver tolerance and coincident coordinates with distinct native world IDs.
No material parameters change between solver modes. The neighbor intervention
is the same predeclared modulus/yield-stress change used in the preceding probe.
The provider's default remains `gs-batched` and translated coordinates.

The provider now verifies the actual resolved SDK solver and captures it in the
process record. `scripts/qualify_mpm_compression.py --rheology-solver` also admits
these explicit modes for a subsequent complete numerical matrix. The independent
matrix auditor requires the selected mode, resolved readback and unchanged
remaining numerical settings. Earlier three-field metadata keeps its original
`gs-batched` interpretation; legacy limits are unchanged.

## Assessment and limits

`labenv/mpm_solver_audit.py` independently checks frozen inputs, SDK/producer
sources, actual owned exits, native particle/collider identities, material
readbacks, full platen cycles and original state snapshots. It binds all 960 raw
SDK diagnostic records per case and recomputes work, residual height and peak
force from the actual observations.

For each solver it compares duplicate worlds, both elastic worlds against the
single-world reference, and both unchanged worlds before/after the neighbor
intervention. Peak force and loading work use the original strict **2%** limit;
absolute residual-height-strain differences must be below **0.02**. Raw execution
integrity, observed loading and numerical comparisons are separate fields. An
underconverged or unresponsive solver does not become a successful material model
through a clean process exit.

Even a mode passing every isolation control does **not** close numerical
qualification. Elastic recovery, material contrast, floor contact and timestep/
particle-refinement sensitivity remain necessary, followed by independent audit.
Native instrument coupling and empirical validation remain separate requirements.
No residual scaling or convergence is inferred beyond the captured SDK reports.

## Run and current ownership

```bash
taskset -c 16-31 vendor/IsaacLab-Arena/.venv/bin/python \
  scripts/run_owned_command.py --output reports/my-rheology-owner -- \
  vendor/IsaacLab-Arena/.venv/bin/python -X faulthandler \
  scripts/probe_mpm_rheology_isolation.py --output reports/my-rheology-probe
```

Use fresh output directories. `--after-owner-record` can serialize against an
exact process generation. Source, SDK and input digests are rechecked before and
after each fresh worker. Interrupts and fatal exits retain owned evidence.

Output `reports/mpm-rheology-isolation-001`, under supervisor **032**, is now
complete. Its nine workers exited normally. This host exposes one RTX 4080;
subsequent qualifications retain exclusive GPU ownership. Biology optical run
**033** then produced an episode but missed its post-close audit because of SDK
fast shutdown; that original attempt remains unqualified. Unchanged model-plan
transfer **034** has started. Operator-only GPU snapshot **035**, reference/model
programs **037/038** and actual fresh-rehearsal campaign **039** remain in order.

The separate [operator ownership diagnostic](mpm-operator-isolation.md) passed
20 initial CPU assembly checks and retained its first failed annotation attempt.
It executes no iterative solve or particle advection and cannot close these
full-cycle criteria or establish GPU isolation. Its GPU mirror remains queued.

Software qualification **129 passed 618 tests**, with no failures/errors/skips
and unchanged sources. Nineteen targeted checks include actual retained duplicate
and neighbor failures, strict-limit boundaries, solver-only interventions and
rejection of a summary-only qualification. These are software/old-evidence checks,
not execution of the nine new GPU cases.
