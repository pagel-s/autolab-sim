# Coordinate and world-isolation diagnosis

This is development of the unqualified cyclic MPM provider. The preceding
refined case completed but its nominally identical elastic worlds differed by
51.1% in peak force. That failed the original 2% criterion.

The new diagnostic freezes four controls before any GPU worker starts:

| Control | Worlds | Intervention |
| --- | ---: | --- |
| Single elastic | 1 | Original elastic specimen at the origin |
| Translated control | 3 | Original elastic/plastic/elastic jobs at their original 0/0.2/0.4 m offsets |
| Coincident coordinates | 3 | Same jobs at common coordinates, retaining separate native world IDs |
| Neighbor perturbation | 3 | Same common coordinates; change only the middle world's modulus and yield stress |

Coordinate coincidence occurs inside these separate scientific-solver jobs.
It does not move, overlap or simplify the furnished mobile laboratories.
Coincident positions alone would not demonstrate isolation: the single-world
comparison and independent neighbor intervention are required controls.

Every case uses the original 2.5 mm particle pitch, 1/240 s timestep, four-second
cycle, PIC integration, `pic8` contact and 1000-iteration budget. Each case starts
in a fresh owned process and acquires the ordinary GPU lease. Source snapshots,
original baseline, case definitions, solver sources, raw cycles and fatal exits
are retained. The default provider still uses translated coordinates; the new
coordinate mode is explicit and opt-in.

The independent assessment recomputes force, work and residual height from every
actual cycle. It checks particle/collider world IDs, specimen mass, captured
implementation/SDK and exact interventions. Duplicate peak response retains the
original 2% limit. Work and residual comparisons are separately reported.
No outcome of this diagnostic awards full numerical qualification, native
instrument integration or empirical fidelity. The original recovery,
timestep/resolution and material-contrast matrix remains necessary.

```bash
taskset -c 16-31 vendor/IsaacLab-Arena/.venv/bin/python \
  scripts/run_owned_command.py --output reports/my-coordinate-owner -- \
  vendor/IsaacLab-Arena/.venv/bin/python -X faulthandler \
  scripts/probe_mpm_world_coordinates.py --output reports/my-coordinate-probe
```

The CPU affinity above is the declared diagnostic configuration tested on this
host, not a portable hardware prescription or an established crash repair.
Use fresh output directories. `--after-owner-record` optionally waits for an
exact PID/start/command generation; a saved running marker is insufficient.

Completed output: `reports/mpm-coordinate-isolation-001`, supervised owner 029,
executed all four cases and exited. Independent assessment passed **59/70
controls**, rejecting duplicate peak responses (approximately 28–34% differences)
and the third world's response to a neighbor-material intervention. The original
2% limit remains unchanged. Arena owner 030 subsequently began physical execution;
dependency exit did not imply MPM scientific success.

The [next solver-controlled diagnosis](mpm-rheology-isolation.md) is frozen under
owner 032, after local-model owner 031. It compares SDK-supported numerical
algorithms without changing the material, contact, discretization or acceptance
limits. Software qualification 129 passed 618 tests; its nine fresh GPU cases
remain waiting and do not yet supply numerical qualification.
