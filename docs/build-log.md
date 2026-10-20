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


## 2026-10-20, 15:43–16:01 UTC — scientific mission and GPU qualification

- Downloaded/pinned Qwen3-4B-Instruct-2507 locally; added immutable per-run source
  snapshots and complete model/tool traces. Ran 12 live diagnostic episodes and
  nine material-mission episodes across three documented interface versions.
- Connected two published BEAR compression records to live proxy-mass weighing.
  Physical support bias reverses the apparent ranking; deterministic recovery
  restores it. This is a selected development pair, not an independent test.
- Preserved failed v2 lifecycle and v3 unit-conversion runs. Added explicit task
  semantics and a public-data calculator. V4 yields valid direct and rehearsal-
  access recommendations, invalid extra-reasoning recommendation. No successful
  agent calls rehearsal; no rehearsal benefit demonstrated.
- Added cost/outcome CSV, local trace playback, interactive measured replay/live
  Isaac controls, and a camera-evidence browser. [Viewing runbook](research-console.md).
- GPU PhysX checks pass for 1, 8 and 32 contact fixtures after correcting static
  support motion to a kinematic actuator. Isolated intervention, force conservation
  and restored readings verified. [Timing evidence and limits](gpu-contact.md).
- Cosmos checkpoint metadata pinned, but model files are access-gated. No terms
  accepted or identity shared. No Cosmos inference result claimed.
- Inspected official Arena source at `dc775643623c501a755fa372613051a06733ee0b`;
  no adapter or integration qualification claimed.
- Software suite: 112 tests passed, including HTTP boundaries, mission lifecycle,
  private-truth separation, calculator behavior and stale measurement handling.

## 2026-10-20, 16:03 UTC — live console handoff verification

- Started the live console on localhost:8785. Browser controls measured 7.092 g
  with shared support, marked the reading stale after withdrawal, reweighed at
  8.000 g, and returned a scientifically valid accepted measurement.
- Verified agent replay advances to the actual recorded diagnostic and displays
  the recorded response and independent final score. Inspected the saved live
  camera frame at `reports/research-console-live.png`.
- Browser screenshot capture timed out; UI state checks and simulator camera
  inspection succeeded. No full-page screenshot claimed.
- Final suite still passes 112 tests. Full stretch scope remains open: independent
  evaluation, biology-agent transfer, robot-operated diagnostics, batched rehearsal
  integration, Cosmos inference, Arena task and multiphysics qualification.


## 2026-10-20T16:15:51.646519+00:00 — approved continuation

- Added a bounded live GPU rehearsal API with separate evaluator audit, invalid-
  plan rejection, budget limits, physical reset and repeated-batch qualification.
  Four parallel development fixtures: uncorrected support cases invalid, corrected
  cases valid; restored initial conditions reproduce readings. 7,200 world steps.
- Fixed GPU reset tensor typing and unsupported individual velocity setters;
  verify the batched velocity reset by reading it back. Retained failed and
  intermediate reports. Concurrent Isaac startup stalled with the live console;
  sequential runtime ownership succeeded and is documented.
- Froze four new placement/support cases in commit `5815947`, then ran 12 LLM
  episodes. Scientifically valid: direct 4/4, extra reasoning 1/4, rehearsal access
  4/4. No rehearsal requests. Same source pair, so no materials-generalization or
  rehearsal-advantage claim. Costs and failures preserved.
- Rechecked Cosmos access: still gated. No account form or license acceptance
  submitted. Software checks: 114 tests passed.
- Updated maintained plan, runbook and results. Live console restored after GPU
  experiments. GPU rehearsal-to-agent wiring, Arena, Cosmos and broader scientific
  process/biology evaluation remain open.
