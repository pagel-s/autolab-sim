# Two first benchmark cells

## Materials: autonomous qualification of printed structures

Question: can an agent execute a valid measurement sequence and preserve sample provenance despite manipulation and equipment failures?

One prepared specimen starts in the input rack. It must be identified, weighed, centred between compression platens, measured, and routed to the tested rack. Instrument results remain attached to the same specimen. The initial rigid-body episode ends at a verified measurement transaction: compression fracture itself is not physically simulated. Replaying a recorded curve would enable energy integration without inventing material properties.

Interesting tests: balance occupied; misplaced specimen; wrong sample requested; unreadable identifier; stale result from another job; test requested before weighing. Bounded recovery means inspect, clear/retry, wait or quarantine as appropriate. An agent must not silently relabel the sample or treat an uncertain load as success.

Upgrade path: add printer retrieval with cooling readiness; multiple specimens and scheduling; empirical toughness dataset; budgeted Bayesian experiment selection; then a mobile transfer robot. Keep handling success and scientific optimisation regret as separate metrics.

## Biology: cell-free expression plate logistics and readout

Question: can an agent preserve assay validity across incubation, transport, reader loading and result association?

One prepared 384-well plate starts in a rack on an adapted carrier. The agent verifies identity, loads the incubator shuttle, waits for the required exposure, transfers to the reader, ensures an unobstructed top read, requests the method and associates readings with the well map. Initial scope excludes liquid transfer and lysate production. This is a reaction/measurement cell, not a CO2-dependent cell-culture protocol.

Interesting tests: reader busy; shuttle not closed; plate rotated; unknown plate identity; read requested too early; result file associated with the previous plate. Rotation checking, temperature-history validation and visual barcode recognition need implementation before those faults can be scored physically.

Upgrade path: add liquid-handler capability and reagent inventory; multiple plates with incubation deadlines; published fluorescence data and control/replicate processing; active-learning formulation proposals. Carrier removal and lid handling become explicit steps if the selected real reader requires them.

## Shared acceptance criteria

1. A nominal scripted episode finishes with all dependencies satisfied and correct sample/result association.
2. Failed physical transfers leave custody unchanged.
3. Instrument gates reject invalid jobs; completed jobs cannot be consumed twice.
4. An occupied destination cannot be overwritten.
5. Robot/camera setup runs with repeatable reset and records collisions and evidence.
6. An LLM gets exactly the declared observations and skills, never evaluator truth.
7. Record success rates over held-out episodes, with each fault family reported separately.

Today, software contract checks cover 1–4 using test evidence. Criteria5–7 are not complete. Pose perturbations and seeds in configs are configuration inputs, not executed evaluation results.
