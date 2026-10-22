# Detailed functional instrument development

Updated 22 October 2026. The complete native two-room workflow passed 51 independent checks; broader device conversion remains open.

## Original model and real references

The native compression frame is being refined from the public [Instron 6800 product documentation](https://www.instron.com/en/products/testing-systems/universal-testing-systems/6800-series/) and the [68TM-5 preinstallation documentation](https://www.instron.com/en/resources/literature/68tm-5-dual-column-table-model-preinstallation-manual/). The manufacturer's internal-components photograph was visually inspected before authoring: guidance columns, screws, crosshead, load-cell assembly and controls motivated the detail. The PDF text was accessible, but pixel retrieval/download failed; a full visual review of its drawings is not claimed.

All distributed geometry and UI polygons are original and unbranded. Manufacturer CAD, photographs, logos and textures are not included. Existing qualified engineering proportions are retained; this is not a dimensional digital twin or a reproduction of the manufacturer's sensing specifications.

## Geometry and interface

`labenv/native_instrument_detail.py` authors beveled graphite covers, steel trim, bearings, column scales, load-cell bands/fasteners, guard seals/handle mounts and a side-mounted display. Crosshead detail is attached to the actual crosshead body; guard detail follows its own moving body. The original physical primitives/material bindings remain unchanged. Two explicit additional collision shapes for the display arm/housing sit inside the monitored `Bench3` compound body. Decorative detail uses those declared proxies; individual screws and trim are not separate collision bodies.

The native display has four force digits and four height digits, units and phase indicators. Missing readings show dashes. Out-of-range values produce a fault state instead of wrapping/truncating digits. The scene's actual segment visibility can be read back independently, including separate sibling-world state. These are public process readings, not evaluator conclusions. A green completed state must require numerical acceptance and completed instrument retraction; it cannot certify the final scientific conclusion.

The existing emergency-stop representation is not an interactive native button. No implemented stop/interlock behavior is attributed to a decorative control. Reference robot skills still use privileged state and IK.

## Qualification

- `reports/native-detailed-room-template-001` preserves the initial USD identifier authoring failure; no native run used it.
- `reports/native-detailed-room-template-002` is a preserved development construction, not a dynamic pass.
- `reports/native-detailed-room-template-003` is the current self-contained detailed scene.
- `reports/native-detailed-room-static-001/qualification.json` passed 12 construction checks: source/input hashes, original colliders unchanged, precisely two added monitored colliders, no external layer/texture dependencies, missing/actual readings, sibling isolation and actuator attachment.
- Three focused interface tests passed, including out-of-range/NaN cases and direct inspection of rendered USD segments.

The original pending dynamic proof described here has now completed; see the completed qualification below. Static construction and tests alone do not establish grasping, clearance, guard behavior or successful science.

Build and inspect:

```bash
vendor/IsaacLab/.venv/bin/python scripts/build_detailed_room.py --output reports/my-detailed-room
vendor/IsaacLab/.venv/bin/python scripts/check_detailed_room.py --room reports/my-detailed-room --output reports/my-detailed-static
```

All ten hackathon workstreams remain active. More detailed functional devices, independent room variations, useful model diagnosis/rehearsal and the remaining scientific providers are still required.

The detailed two-room workflow started at 08:38 UTC on 22 October as `reports/native-room-spatial-detailed-001`. Both actual native displays initialized with setup indicators and dashes. The full physical/scientific and captured readout qualification subsequently passed as recorded below. Software run 052 crashed by SIGSEGV; unchanged-source diagnostic run 053 passed all 389 tests. The unexplained failure is preserved.

## Completed native qualification

`native-room-spatial-detailed-001` completed at the recorded source version with 51/51 independent checks, two valid archived experiments, 106,328 shared physics steps and zero monitored robot/workstation contacts. Own-world scene segment readbacks, exact numerical values and native context/panel images were verified against each actual job trace. Both owned workers exited normally. The preserved current-source readiness snapshot accepts the complete-room and detailed-device gates.

The separate optical template 004 reduces the guard's preview-surface opacity/roughness, preserving all physical shapes and physical material bindings (12 construction checks passed). The distributed layout execution now passed all 51 integration checks, including its own native instrument/context/panel images and process-bound display readbacks. This is a fresh qualification of that fork. Source/physics/data validation and optical presentation remain distinct.
