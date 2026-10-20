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

## 2026-10-20T14:57:22.824837+00:00 — physical measurement qualification

- Ran eight independent contact fixtures in one Isaac world, 1,440 shared physics
  steps. An 8 g specimen read 6.926–7.247 g while a second support carried part
  of its weight. Withdrawing that support restored the reading to approximately
  8 g. The two measured support forces conserve the specimen's weight.
- Evidence: `reports/balance-support/measurements.json`.
- This is contact-derived measurement error, not an injected observation bias.
  It does not establish GPU scaling or autonomous robot manipulation.

## 2026-10-20T15:07:08.429447+00:00 — real LLM and live physics experiments

- Ran 60 local Qwen2.5-1.5B-Instruct episodes: 12 initial supplied-evidence
  pilot episodes, 24 agent-selected rehearsal/replay episodes, and 24 live
  Isaac episodes.
- Added a bounded diagnostic tool interface, development-only rehearsal,
  nominal controls, stale-reading tracking and independent physical validity
  checks. Equal six-call/256-output-token caps in the two follow-up comparisons;
  actual costs and full model/tool traces retained.
- Live run completed 54,000 physics steps in approximately 62 seconds including
  simulator/model startup and inference. This is a single sequential run,
  **not** an isolated physics throughput measurement.
- Live valid submissions: direct 4/8, extra reasoning 4/8, rehearsal access 4/8.
  Each condition failed all shared-support cases and passed all clear-support
  cases. No agent selected rehearsal. There is no demonstrated rehearsal benefit.
- The live agent's diagnostic commands operate a scripted support actuator and
  read contact forces. Rehearsals replay independent development measurements.
  No robot release skill, mobile navigation or complete materials ranking is
  demonstrated by this experiment.
- Evidence: `reports/rehearsal-llm/pilot.json`,
  `reports/contact-agent/results.json`, `reports/contact-agent-live/results.json`
  and `reports/contact-comparison.csv`.
- Reproduction and remaining gates: [rehearsal experiments](rehearsal-experiments.md).
- Goal tracker limitation: a new goal could not be created because an unrelated
  instrument-library goal remained usage-limited. That goal was not falsely
  marked complete. This work was executed directly under the user's authorization.

- Verification after this milestone: 99 software/evidence tests passed, including
  HTTP boundaries, rehearsal isolation, stale readings and force conservation.

## 2026-10-20T15:17:59.816187+00:00 — visual-diagnosis stretch artifact

- Captured 24 real Isaac images across four contact-fixture episodes, three camera
  views and initial/post-withdrawal phases; 8,640 physics steps. Force labels and
  images are aligned to the same settled simulation step.
- Inspected images and corrected framing/material visibility before publishing.
  Evidence is a simple physical fixture, not a photorealistic laboratory.
- Added a public-only, checksum-checked request exporter and an independent
  prediction scorer. Evaluation uses initial frames only; labels and post-action
  evidence are not included in exported requests.
- Scorer sanity checks pass for constant valid/invalid/uncertain policies.
  These are not model results. No Cosmos inference has run in this milestone.
- Full software/evidence suite: 104 tests passed.
- Reproduction and remaining gates: [visual diagnosis](visual-diagnosis.md).
