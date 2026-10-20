# Dated build record

Times below are UTC recording times. Git history and evidence manifests identify the corresponding code. This log distinguishes prepared infrastructure from event-time work; it makes no claim about eligibility under event rules.

## 2026-10-20T14:30:47.955849+00:00 — rehearsal interface milestone

- Added a bounded `rehearse` action to the mission API, available before plan commitment.
- Up to three batches of four trials; each candidate uses the same rehearsal worlds for paired comparisons.
- Worlds are built from an independent development template, never cloned from the final episode. Final faults and source outcomes are not rehearsal inputs.
- Rehearsals return operational completion, timing, sample observations and recent feedback. They release no scientific dataset measurements.
- Added tests for final-state isolation, hidden-fault independence, paired-world identity, recovery behavior and budget enforcement. Full suite: 93 tests passed.
- Saved a deterministic paired materials/biology demonstration under `reports/rehearsal/demo.json`.
- Scope: operational contracts, existing scheduler and optional release retry. No LLM, GPU-parallel rollout, calibrated uncertainty or physical sensor claim.

## Next implementation milestones

1. Connect a real LLM through the same public mission interface and retain model, prompt, cost and latency records.
2. Build a measured balance-support/placement diagnostic in Isaac; validate both correct and incorrect support states.
3. Allow the agent to propose diagnostic steps, rehearse them and revise its execution plan.
4. Compare direct execution, extra reasoning and rehearsal with matched/reportable budgets on separate final cases.
5. Integrate a visual demonstration and produce a figure from actual evaluation results.

Each completed milestone will receive its own timestamp, commit/evidence references and limitations. No background execution is implied by this checklist.
