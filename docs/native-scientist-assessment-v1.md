# Native scientific actor: independent assessment

`integrations/arena/native_scientist_audit_v1.py` assesses one bounded actual-model native laboratory episode. It accepts arbitrary choices from the complete ten-skill menu. It does not require the engineering reference's ten requests, three transfers, two weighings or successful conclusion. The implementation and its 14 adversarial tests are software-verified; an actual run using the newly qualified physical profile is still required before claiming physical or agent qualification.

The actor can choose idle, a refused request, another measurement, an instrument action, acceptance or an explicit unresolved stop. Each choice consumes one of fourteen credits. Inference holds the simulator at a released decision boundary; wall/inference duration is recorded separately from physics steps. This is standard decision-stepped interaction, not real-time autonomous control or a latency robustness result.

## Evidence bindings

- Every selected reply must correspond to exactly one native delivery. The actual model messages, full menu, 64-token bound, call record, choice, world, epoch, event count and held physics step are bound together.
- Public observations are independently reconstructed from exact event prefixes and prior receipts. Equal event counts are permitted for idle and wrong-state refusals. Same-step inspection results cannot enter their own prior observation. No hidden true mass, reward or evaluation enters the public evidence.
- Every requested operation is checked against its actual event segment. Unrequested diagnosis, assays, transfers or forced finalization are refused qualification. Contacts, lift, physical release, destination position and support revision are checked for every operation actually performed.
- Actual native body mass and inertia are read before and after execution. A terminal evaluator's mass declaration cannot replace those readbacks. Accepted mass and energy are bound to the latest current acquisition and actual completed instrument job.
- Each executed assay requires fresh own-world/epoch loading, job identity, native guard actuation, source-bound Newton trace, independently recomputed mesh energy and volume, unchanged work/energy and force-balance gates, and six actual native mesh/actuator readbacks.
- The actual imported SDK module path and hash must match the admission snapshot. In particular, Arena's imported IsaacLab submodule manager cannot be replaced by the different top-level IsaacLab installation merely because both filenames match.
- The independent tokenizer worker must exit cleanly. All terminal actual calls, rather than a successful prefix, must match the copied review records. Actual generated IDs must decode to the exact reply and known EOS under the same pinned model/process generation. Valid-ID substitution, different text, different generation and generation routes in the tokenizer review are rejected.

## Outcomes and limits

`execution_integrity_passed` qualifies the complete recorded evidence path. `native_complete_bounded_workflow_qualified` additionally requires a scientifically valid archived conclusion. A clean but biased accepted mass can produce `scientifically_invalid_archive: true`; this is not silently reclassified as a successful scientific experiment. Budget exhaustion or an agent's explicit unresolved stop remain unresolved. An evidence gap, unknown physical path or unexpected physical failure withholds all qualification flags.

The assessor verifies its terminal owned native worker and token worker. It deliberately leaves `terminal_supervisor_qualified: false` because assessment occurs while the outer qualifier is still running. Token consistency is not cryptographic authentication of generation. The source snapshot covers owned application code and separately pinned SDK files; it is not a claim that all installed SDK dependencies are closed.

The balance journal retains acquisition quality but not every raw force sample, so this assessor checks the recorded stable-window/released-custody evidence and independent final mass error; it does not claim to independently reconstruct the window mean from raw forces. Elastic energy and element-volume ratios are recomputed from recorded mesh nodes. Substep work is retained in the actual solver trace and bound to the device result; it is not independently reconstructed from the coarser visualization frames.

The scientific process remains a bounded synthetic 8-percent elastic device bridge with a separate rigid handling proxy. There is no empirical material validation, coupled deformable manipulation, fracture, plasticity, learned general robot control, comparative model benefit or discovery claim.

Run the software checks with:

```bash
vendor/IsaacLab/.venv/bin/python -m unittest tests.test_native_scientist_audit_v1 -v
```
