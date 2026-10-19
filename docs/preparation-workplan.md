# Three benchmark campaigns: preparation status

Order: (1) mechanical discovery, (2) cell-free campaign rescue, (3) semiconductor mapping. See [evidence and commands](campaign-evidence.md) and [frozen v1 contract](benchmark-contract.md).

## Four preparation areas

1. **Specifications and evaluation:** executable budgets, public actions/observations, independent operational/scientific scores, fixed development/evaluation cases and failure taxonomy are implemented. Fourteen fixed contract cases pass. The cases are public and have explicitly limited generalization claims; a confidential blind evaluation set is not supplied.
2. **Physical correctness:** moving-link contact monitoring, measured support/settling/orientation, actual robot-collider clearance and driven-drawer end-position checks are implemented. Negative collision, orientation, clearance and obstruction fixtures pass. The four-tip probe passes nominal, retract, edge and recovery checks. Configured routes are tested; arbitrary layouts and swept-volume planning are not validated.
3. **Flexible environments:** multiple samples, separate physical inventory/archive slots, occupancy, resource ownership, dependency gating, downtime and bounded waiting are implemented. Providers and per-station approach routes are configurable. A second biology case swaps lysate and outage duration without changing the policy. Station rotation, arbitrary labware and mobile robots remain unsupported, rather than silently approximated.
4. **Scientific validation:** checksummed releases, SI conversion, force-curve analysis, control normalization, uncertainty propagation, replicate-quality recognition and no unretrieved-outcome exposure are implemented. Published rounded fluorescence yields are reproduced. Replay cannot supply new independent experiments or predict novel biochemical/electrical/mechanical responses.

## Completed acceptance evidence

- [x] Materials: eight-selection contract campaigns, wrong-unit and budget gates, two-specimen physical workflow, and full eight-experiment physical acquisition campaign with collision/clearance checks.
- [x] Biology: multi-plate contract workflow, outage handling, source controls, propagated standard errors, ranking and repeat-request scoring; physically demonstrated three-plate handling (see latest run report).
- [x] Semiconductor: pinned spatial measurements, measurement budget, dark/light command ordering, physical four-tip contact and edge rejection; physically demonstrated mapping campaign (see latest run report).
- [x] Shared: frozen case definitions, failure taxonomy, source provenance manifests and separate negative fixtures.
- [x] Regression: 49 tests pass; 14 fixed contract cases pass.

## Still open — do not claim the original preparation ambition is fully complete

- [x] Alternate biology configuration physically validated at seed 907: three plates, extended outage, one placement recovery and zero unintended contacts.
- [ ] Broader physical coverage over additional seeds and layout perturbations.
- [ ] Source-specific biology incubation duration, independent-repeat data and invalid-control recovery using fresh experiments. Current duration and repeat threshold are transparent benchmark assumptions.
- [ ] Source-calibrated semiconductor coordinates, true film masks and raw I/V if the goal extends beyond the explicitly synthetic contact fixture.
- [ ] General collision-aware planning, swept-volume clearance, mobile manipulation and low-level learned control across these campaign configurations.
- [ ] Scientific-agent tool wiring, comparative LLM evaluation and policy training on the three new campaigns; existing earlier single-plate results do not count as this evaluation.
- [x] Final physical rerun review: two-specimen materials, eight-experiment materials, three-plate biology and semiconductor contact recovery passed.
- [x] Checkpoint `7223003` uploaded to private `pagel-s/autolab-sim`, branch `feat/three-benchmark-campaigns`.

Passing a symbolic contract does not establish physical correctness. Passing rigid-body handling does not validate a scientific surrogate. These limits are part of the benchmark definition and must remain visible in demonstrations and results.

The subsequent [hardening pass](hardening.md) adds acquisition invalidation, terminal backend errors, fresh-report checks and bounded measurement retention.
