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

Do not run concurrently with another Isaac application. The first development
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

Original qualification boundary: two stations and one declared transfer. The sequential extension below is now qualified for its declared layout. The
larger facility scheduler is not yet invoking this backend. Next steps are to
connect physical handoff evidence to scheduler state, support sequential transfer
jobs and qualify changed layouts and blocked-route recovery. Parallel complete
laboratories come after that physical workflow is stable.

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
