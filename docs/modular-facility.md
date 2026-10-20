# Modular facility prototype

Built 2026-10-20. This extends the existing three benchmark campaigns without replacing their qualified small-cell implementations.

## What is implemented

One facility runtime, a public-observation reference scheduler and a loopback agent API operate two configurations:

- Materials: two printers with removable build plates, a cooling/release station with two empty-plate return slots, an inspection camera fixture at the cooling/release station, an identification/weighing station, a guarded compression instrument, three-slot archive, supply rack and separate two-slot quarantine rack. Two specimen proxies are provisioned on printer sheets. Printing/cooling/detachment are declared process jobs; weighing/compression release pinned BEAR data.
- Biology: a liquid-handler deck with two plate nests, reagent positions, tip rack and tip waste; two incubators; two readers; a paired sealing/peeling workstation; three-slot archive; and separate two-slot quarantine rack. Two plate jobs run preparation contracts before releasing existing control-bearing cell-free data. The first reader has an outage; the scheduler can use the other reader.

The materials layout includes an injected 18 mm docking offset. The first docking attempt is rejected, and a localization-refinement command clears the declared contract fault. This is not a measured physical docking experiment.

Both layouts compose into separate 10 × 7 m OpenUSD rooms with eight benches, device assets, explicit dock markings, samples, a mobile base prototype with a retained-load tray, and a supported Franka model added by the Isaac renderer. All room dimensions, hardware envelopes and process durations in this extension are engineering/benchmark assumptions.

The materials sequence is now:

`identify → print → cool for removal → transport sheet → condition → detach into specimen carrier → inspection checkpoint → transport → verify identity → weigh → guarded compression → archive`

A specimen initially travels with its build sheet. Detachment changes its carrier type and retains the empty sheet in a finite return slot; full return storage blocks detachment. `pick → stow → navigate → dock → unstow → place` separates stationary manipulation from travel. Navigation with a gripper-held sample is rejected. Access to the tester must be open for loading/unloading and closed for testing; an operating tester cannot be opened. These are tested operational contracts, not physical safety certification.

This is a bounded two-specimen campaign. Automatic empty-sheet return/reuse and continuous printer replenishment are not implemented; return-storage exhaustion is explicitly rejected rather than silently discarding labware.

![Materials room](../reports/facilities/materials-mobile-facility/overview.png)

![Materials aisle](../reports/facilities/materials-mobile-facility/aisle.png)

![Biology room](../reports/facilities/biology-mobile-facility/overview.png)

## Evidence boundaries

| Layer | Current evidence |
|---|---|
| Facility orchestration | Executed operational contracts with concurrent jobs, custody, occupancy, capabilities, outage checks and docking rejection/recovery |
| Data | Existing checksummed published providers; measurements released only after the matching completed job, with bounded paging |
| Room | Isaac stage load, 90 physics steps with a stationary arm, and three camera outputs per room |
| Isolated specimen transfer | Fixed-arm release-nest → balance nominal/recovery cases passed with zero unintended contacts; not a full-room mobile transfer |
| Tester shield | Isolated open/close/obstruction/recovery test passed using measured joint position; not integrated mobile loading |
| Mobile locomotion and manipulation | **Not physically validated or connected to the facility API** |
| Printing/cooling/detachment | Explicit discrete-event process model; provisioned specimen proxies, no deposition, thermal or adhesion solver |
| Scientific evaluation | Facility report scores workflow completion only; the earlier campaign scientific scorers are not yet integrated here |

The API is usable now for planning/tool-use experiments, but its navigation and pick/place acceptance is contract-level. The room renders do not prove manipulation reachability. The robot footprint check covers a configured planar envelope, not a moving arm's swept volume. Do not present a successful facility contract as an embodied-agent result.

The station scanner is a geometric interface prototype; `inspect` currently returns contract identity, not camera/OCR measurements.

## Separation of concerns

`configs/facilities/` contains independently referenced robot, device-catalog, layout and workflow files. Sample manifests carry labware and provider bindings. Physical coordinates do not appear in workflow steps.

`labenv/facility.py` validates capability/carrier compatibility, DAG dependencies, slot occupancy, process durations, docking envelopes, graph connectivity and conservative XY obstacle clearance. It owns custody, process locks, concurrent device jobs and bounded episode actions.

Carrier changes are explicit workflow effects, not silent geometry substitutions. The robot footprint was enlarged to cover the rear transport cradle, and dock positions moved accordingly. The distance envelope remains a coarse gate, not an IK certificate.

`ContractMobileBackend` is the current robot adapter. Its `navigate`, `dock` and `transfer` interface is an extension seam, not a certificate that a new controller works. Future physical adapters must enforce collision and contact checks and propagate uncertain custody.

`PublishedProviders` releases published outcomes separately from transport. It can be replaced through constructor injection; only the provider kinds explicitly supported by configuration are accepted. New labware, device capabilities and providers require appropriate models/adapters and validation.

`scripts/run_facility.py` uses only public observations and actions. It works without domain-name branches for both examples. Its decisions are deterministic and not learned. The scheduler starts independent process jobs before waiting, prefers the currently loaded compatible station and avoids known unavailable instruments.

`labenv/facility_api.py` adapts the same environment to the existing HTTP transport. Public state excludes source parameter bindings and private backend errors. This is a process boundary, not a sandbox for untrusted Python code.

## Run

From the repository root, with datasets prepared as in the [team runbook](hackathon-runbook.md):

```bash
python3 scripts/run_facility.py
python3 scripts/run_facility.py --config configs/facilities/biology.facility.json
```

Each writes `reports/facilities/<configuration-id>/contract.json`. Require a freshly written `status: passed`, `success: true` and `backend_error: null`. Inspect the trace and evidence mode. These commands overwrite those reports; archive earlier evidence first.

Start the new loopback API (no GPU required):

```bash
python3 scripts/serve_facility.py --port 8783
```

In another terminal:

```bash
curl http://127.0.0.1:8783/observe
curl http://127.0.0.1:8783/actions
curl -H 'Content-Type: application/json' \
  -d '{"action":"navigate","station":"balance"}' http://127.0.0.1:8783/step
curl -H 'Content-Type: application/json' \
  -d '{"action":"dock","station":"balance","refine":false}' http://127.0.0.1:8783/step
curl -H 'Content-Type: application/json' \
  -d '{"action":"dock","station":"balance","refine":true}' http://127.0.0.1:8783/step
```

The first dock is deliberately rejected; the refined attempt succeeds in the contract model. `/reset` accepts only `{}`. No evaluator-report endpoint exists. Stop the server with Ctrl-C. Session reports are stored separately under `reports/facility-server/`.

Rebuild room assets using the installed OpenUSD environment:

```bash
.venv-assets/bin/python scripts/build_facility_assets.py
.venv-assets/bin/python scripts/build_facility_assets.py --config configs/facilities/biology.facility.json
```

On another prepared machine the installed Isaac Python can also supply `pxr`. The `.venv-assets` helper is local and not committed.

Render each room sequentially using the licence-accepted installed Isaac runtime:

```bash
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/render_facility.py
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/render_facility.py --config configs/facilities/biology.facility.json
```

Check fresh `render.json` reports and `overview.png`, `aisle.png`, `workstations.png`. The material view includes simplified stationary specimens, not printed specimens generated by a deposition simulation.

## Extension checks

Tests run both domains with the same scheduler; relocate a station through configuration; add a compatible printer; reject missing capabilities, unsupported providers/carriers, blocked/disconnected routes and out-of-envelope station positions. They also cover concurrent processing, cooling custody locks, occupied destinations, malformed actions, action budgets, backend failure privacy, docking tolerances, measurement release and the HTTP boundary.

The handling revision also checks retained build-plate identity/capacity, rejection of a build plate on a specimen-only balance, secured transport, and guarded loading/testing.

These checks establish operational extensibility. Changes to layouts still require rebuilding the USD scene and physically validating new routes.

## Grounding

- [BEAR mechanical discovery](https://doi.org/10.1126/sciadv.aaz1708): source for the fabrication/testing workflow and recorded compression data. Our mobile transport and room layout are adaptations.
- [Cell-free active learning](https://doi.org/10.1038/s41467-020-15798-5): source for the biological endpoint measurements. Our instrument arrangement and schedule are adaptations.
- [Mobile robotic chemist](https://www.nature.com/articles/s41586-020-2442-2): precedent for mobile laboratory operation, not the scientific task implemented here.
- [Mobile microplate handling](https://pmc.ncbi.nlm.nih.gov/articles/PMC11752899/): precedent for navigation followed by precision instrument localization; our current contract does not implement that visual/tactile controller.
- [Prusa removable spring-steel sheets](https://help.prusa3d.com/article/smooth-steel-sheet_196550) and [cooling before removal](https://blog.prusa3d.com/how-to-print-on-a-powder-coated-sheet_30178/): physical interface references. The proposed automated sheet-release fixture is our engineering adaptation, not a demonstrated reproduction.
- [Instron debris shields and interlocks](https://instron.com/en/products/testing-accessories/load-frame-accessories/debris-shields/): reference for a guarded test space with loading access. Our shield geometry and software interlocks are not safety-certified hardware.

## Isolated transfer qualification

The new `release_nest.usda` has explicit support, guide and load-frame geometry. A bounded Isaac test uses the existing contact-aware arm controller to pick a released specimen, place it on the balance and read support-force mass. A second run injects a 12 mm placement offset and requires rejection plus a successful regrasp/reseat.

```bash
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/run_transfer_qualification.py
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/run_transfer_qualification.py --fault misaligned_load
```

Read fresh `reports/transfer-qualification/<fault>-1201/acceptance.json` and the adjacent compressed episode. This is an isolated fixed-arm test at a known pose, **not proof of room-scale mobile docking, printer extraction, build-sheet bending or adhesion release**. Gate criteria include bilateral grasp contact, lift, position error ≤2 mm, drift <0.2 mm, measured support, orientation, robot clearance and no unintended contact.

Recorded seed 1201 results:

| Case | Final position error | Unintended contacts | Measured mass |
|---|---|---|---|
| Nominal | 1.054 mm | 0 | approximately 8.000 g |
| Misaligned placement and recovery | 1.023 mm | 0 | approximately 8.000 g |

The failed initial placement in the recovery case is retained in the episode trace; the final accepted position is not substituted for that failure.

## Tester-shield fixture acceptance

```bash
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/run_guard_qualification.py
```

`reports/guard-qualification/acceptance.json` records five checks: closed, open, obstructed closing, reopening and recovered closing. The 790 mm opening command produced approximately 787.6 mm travel. A deliberately injected obstacle left 230.0 mm residual opening, so the ≤5 mm closed-position gate rejected closure. After clearing the obstacle, the shield closed successfully. This proves the isolated driven-joint/obstruction gate, not protective performance against fragments or certification of an interlock.

The protocol-mission extension passes 88 software tests and both operational workflows. See `reports/facilities/acceptance.json` for current action counts and configuration hashes. These action counts include explicit tray stowing/retrieval and the materials docking retry.

## Preparation and recovery extension

The biology sequence is `identify → dispense → seal → incubate → unseal → fluorescence read → archive`. Sealed plates are required for this example's incubation, and unsealed plates for reading. This is a selected interface contract, not a claim that all readers require unsealing. State changes occur only when jobs complete; dependencies prevent premature processing.

Each dispensing job consumes one configured tip-set unit, one reagent-aliquot unit and one tip-waste-capacity unit. Sealing consumes one seal; peeling consumes one seal-waste-capacity unit. Each resource starts at four units for the two-plate demonstration. All quantities are **abstract benchmark units**, not validated well-level recipes or microlitre volumes. Reservation occurs atomically at job start; failed admission consumes nothing. Public observations expose remaining stock. Episode reset restores stock. In-episode physical replenishment is not implemented.

Materials inspection now acquires a declared residual-material observation from the contract backend. A 0.5 mm tolerance gates weighing and compression; one release retry requires reinspection. This is **not camera-based defect detection or calibrated geometry physics**. See [protocol missions](protocol-missions.md) for the fault fixtures, information boundary and tests. Quarantine stations accept compatible carriers through ordinary placement actions, preserve custody and finite occupancy, and cannot satisfy the successful archive step. Quarantine does not automatically mark an episode successful or manufacture a replacement sample. The adaptive reference scheduler can retry incomplete release once and reinspect. It does not implement quarantine/replacement recovery.

The supply rack is a storage geometry prototype. Biology's consumable positions are on the pipetting deck. Liquid-handler and seal-station USD files are newly built physics-oriented proxies, **not conversions of the detailed browser-gallery pipetting robot**. Gantry motion, aspiration/dispensing accuracy, tip pickup/ejection, film mechanics and internal transfer between sealing/peeling modules are not qualified. Published biological endpoints remain fixed replay: changing preparation contracts does not predict a new yield.

Equipment scope is now frozen for this phase. Next priorities are physical mobile transfer, qualified preparation interfaces, a genuine inspection result, recovery policy, scientific scoring and comparative agent evaluation.

Reference examples consulted before building these proxies:

- [Opentrons Flex components](https://docs.opentrons.com/flex/system-description/robot/): enclosed gantry/deck and waste arrangement.
- [Opentrons quick transfer](https://docs.opentrons.com/flex/touchscreen/quick-transfer/): explicit source, destination, tips and waste positions.
- [Azenta automated sealing and peeling](https://www.azenta.com/learning-center/resources/automate-microplate-sealing-peeling-with-a4s-xpeel): separate seal and peel operations, combined here as one logical workstation.

The additional stations, dimensions and scheduling durations are our engineering assumptions; these examples do not establish manufacturer-equivalent performance or publication-exact automation.

## Next physical acceptance gates

1. Select a supported mobile-base asset and qualify wheel-ground dynamics, localization and stopping.
2. Validate a single docking location, stationary arm reach, carrier grasp, transport retention and verified placement.
3. Connect those skills to the facility backend with measured pose/contact evidence and fail-closed custody.
4. Extend to the full room, including obstacles, arm swept volumes, instrument doors and blocked docks.
5. Attach existing campaign scientific scoring and an LLM connector, then compare policies on fixed cases.

Until these pass, keep the original small-cell physical campaigns as the embodied evidence baseline.

## Protocol mission interface

The [four-level protocol benchmark](protocol-missions.md) adds plan validation, bound instrument choices, experimental-design checks, causal inspection gates, final scientific submissions and a separate loopback agent interface. Scientific scores are available in the mission wrapper; the standalone facility report still scores workflow completion only.
