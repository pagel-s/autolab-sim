# Current Isaac setups

Saved renders from executed physical checks, reviewed 2026-10-20. These are engineering prototypes with simplified geometry, not the photorealistic browser equipment gallery. They do not show a live running simulation.

Also available: [larger configurable materials and biology rooms](modular-facility.md), with a shared facility runtime. The new mobile-base scenes are rendered in Isaac, but their motion API currently uses operational contracts rather than validated mobile physics.

## 1. Materials discovery cell

![Materials cell with robot, balance, compression fixture and specimen slots](../reports/campaign-physics/materials.multi.environment-301/1-initial.png)

Franka arm and parallel gripper; input specimen slots; open-pan balance; compression station; separate archive slots.

Workflow: identify → pick → weigh → load compression fixture → acquire recorded force data → archive → recommend the best tested energy-per-mass candidate.

The image is the two-specimen handling configuration (seed 301). The eight-candidate physical campaign separately provisions each selected specimen by a reset. Physical handling and support-force weighing are simulated; material fracture is not.

## 2. Biology campaign-rescue cell

![Biology cell with robot, prepared plates, incubator and reader](../reports/campaign-physics/biology-907-biology.evaluation.environment/1-initial.png)

Franka arm and plate gripper geometry; three prepared-plate input positions; incubator; fluorescence reader with loading mechanism; archive positions.

Workflow: identify prepared plate → incubate → schedule around reader downtime → load/read → archive → normalize controls → rank formulations and request independent repeats where evidence is insufficient.

The image shows the alternate configuration (seed 907). This is plate handling and scheduling with recorded fluorescence, not liquid dispensing, biochemical kinetics or generation of new repeat experiments.

## 3. Semiconductor characterization fixture

![Semiconductor XYZ gantry with four-tip probe contacting a film](../reports/probe-contact/nominal.png)

XYZ/yaw gantry; four independently sprung probe tips; film support and synthetic circular film. This is a dedicated fixture rather than a complete robot-served laboratory cell.

Workflow: approach selected position → verify four-tip contact → dark/light acquisition sequence → retract/reposition → predict unmeasured positions and select a film.

The image is the nominal contact acceptance check. The separate physical mapping campaign demonstrates edge-contact rejection and recovery. Film exchange is external; electrical and optical responses are recorded-data replay.

## Reproduce and inspect

Use the [runbook](hackathon-runbook.md) for commands and report locations. The [campaign evidence](campaign-evidence.md) links source publications and distinguishes contracts, physical handling and scientific replay. New agents still need to be evaluated on these campaigns.
