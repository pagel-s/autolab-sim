# Modular facility prototype

Built 2026-10-20. This extends the existing three benchmark campaigns without replacing their qualified small-cell implementations.

## What is implemented

One facility runtime, a public-observation reference scheduler and a loopback agent API operate two configurations:

- Materials: three printers, balance, compression instrument and three-slot archive. Two specimens are provisioned on printer beds. Printing/cooling are declared process jobs; weighing/compression release pinned BEAR data.
- Biology: plate intake, two incubators, two readers and three-slot archive. Two prepared plates use existing control-bearing cell-free data. The first reader has an outage; the scheduler can use the other reader.

The materials layout includes an injected 18 mm docking offset. The first docking attempt is rejected, and a localization-refinement command clears the declared contract fault. This is not a measured physical docking experiment.

Both layouts compose into separate 8 × 7 m OpenUSD rooms with six benches, device assets, explicit dock markings, samples, a mobile base prototype and a supported Franka model added by the Isaac renderer. The FDM printer is original reference-inspired geometry. All room dimensions, hardware envelopes and process durations in this extension are engineering/benchmark assumptions.

![Materials room](../reports/facilities/materials-mobile-facility/overview.png)

![Materials aisle](../reports/facilities/materials-mobile-facility/aisle.png)

![Biology room](../reports/facilities/biology-mobile-facility/overview.png)

## Evidence boundaries

| Layer | Current evidence |
|---|---|
| Facility orchestration | Executed operational contracts with concurrent jobs, custody, occupancy, capabilities, outage checks and docking rejection/recovery |
| Data | Existing checksummed published providers; measurements released only after the matching completed job, with bounded paging |
| Room | Isaac stage load, 90 physics steps with a stationary arm, and three camera outputs per room |
| Mobile locomotion and manipulation | **Not physically validated or connected to the facility API** |
| Printing/cooling | Explicit discrete-event process model; provisioned specimen proxies, no deposition or thermal solver |
| Scientific evaluation | Facility report scores workflow completion only; the earlier campaign scientific scorers are not yet integrated here |

The API is usable now for planning/tool-use experiments, but its navigation and pick/place acceptance is contract-level. The room renders do not prove manipulation reachability. The robot footprint check covers a configured planar envelope, not a moving arm's swept volume. Do not present a successful facility contract as an embodied-agent result.

## Separation of concerns

`configs/facilities/` contains independently referenced robot, device-catalog, layout and workflow files. Sample manifests carry labware and provider bindings. Physical coordinates do not appear in workflow steps.

`labenv/facility.py` validates capability/carrier compatibility, DAG dependencies, slot occupancy, process durations, docking envelopes, graph connectivity and conservative XY obstacle clearance. It owns custody, process locks, concurrent device jobs and bounded episode actions.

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

These checks establish operational extensibility. Changes to layouts still require rebuilding the USD scene and physically validating new routes.

## Grounding

- [BEAR mechanical discovery](https://doi.org/10.1126/sciadv.aaz1708): source for the fabrication/testing workflow and recorded compression data. Our mobile transport and room layout are adaptations.
- [Cell-free active learning](https://doi.org/10.1038/s41467-020-15798-5): source for the biological endpoint measurements. Our instrument arrangement and schedule are adaptations.
- [Mobile robotic chemist](https://www.nature.com/articles/s41586-020-2442-2): precedent for mobile laboratory operation, not the scientific task implemented here.
- [Mobile microplate handling](https://pmc.ncbi.nlm.nih.gov/articles/PMC11752899/): precedent for navigation followed by precision instrument localization; our current contract does not implement that visual/tactile controller.

## Next physical acceptance gates

1. Select a supported mobile-base asset and qualify wheel-ground dynamics, localization and stopping.
2. Validate a single docking location, stationary arm reach, carrier grasp, transport retention and verified placement.
3. Connect those skills to the facility backend with measured pose/contact evidence and fail-closed custody.
4. Extend to the full room, including obstacles, arm swept volumes, instrument doors and blocked docks.
5. Attach existing campaign scientific scoring and an LLM connector, then compare policies on fixed cases.

Until these pass, keep the original small-cell physical campaigns as the embodied evidence baseline.
