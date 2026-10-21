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

Current boundary: two stations and one declared transfer per qualification. The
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
