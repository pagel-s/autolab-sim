# Hackathon preparation and delivery plan

Recorded 2026-10-20. Baseline implementation: `dbe6659`, branch `feat/three-benchmark-campaigns`.

## Objective

Test whether an LLM can execute a literature-grounded laboratory campaign, recover from operational failures and make a good scientific recommendation under a fixed experiment budget. Keep workflow, layout, device, scientific-provider and agent interfaces separate so new tasks can be added later.

Use materials mechanical discovery as the flagship demonstration. Biology campaign rescue and semiconductor mapping demonstrate extension to other workflows. This is a proposed presentation priority, not removal of either campaign.

## Current foundation

| Component | Evidence | Remaining gap |
|---|---|---|
| Materials | Eight-experiment physical reference campaign; 56 placements; zero unintended contacts | Prepared samples and replayed compression data; no fabrication/fracture simulation |
| Biology | Three-plate physical campaigns in two configurations; outage waits, placement recovery, analysis of 237 formulations | No biochemical kinetics or fresh independent biological repeats |
| Semiconductor | Four-tip contact fixture; rejected edge contact and recovery; 18-position physical mapping campaign | Synthetic film geometry; published measurements rather than electrical physics |
| Shared infrastructure | Configurable contracts, budgets, provenance, traces, occupancy, dependencies and separate scientific/operational scoring | Campaign-wide scientific-agent tool integration |
| Hardening | 49 software tests and 14 fixed contract cases passed at the baseline | Broader physical seeds and layout perturbations |
| Agents | Earlier single-plate agent experiments | Comparative LLM evaluation and learned policies for these three campaigns |

Reference-policy success is not evidence of LLM performance. The visual equipment gallery is not a physics-qualified instrument library. Current robot skills use privileged-state IK internally. Arbitrary layouts, mobile robots and general collision-aware planning are not supported.

See [evidence](campaign-evidence.md), [hardening](hardening.md), [setup views](setups.md) and [runbook](hackathon-runbook.md).

## Before the event

1. **Freeze and disclose the foundation.** Record the prepared commit and distinguish it from event contributions. Confirm rules on prepared code. Do not advertise earlier work as created during the event.
2. **Reproduce on team hardware.** Give a teammate the runbook. Confirm repository access, pinned runtime, data checksums and one complete physical smoke run on each assigned simulator machine. Local RTX 4080 validation does not qualify other GPUs.
3. **Freeze evaluation.** Use equivalent tools, observations, budgets and scientific data across agents. Preserve evaluator-only information. Keep final evaluation cases separate from tuning; existing public cases are not a confidential blind set.
4. **Prepare integration and demonstration.** Define inventory, action, measurement-reading and submission tools; prepare result tables and a clearly labelled reference-policy recording. Record the remaining integration work as event work.

Completion gate: another teammate can reproduce a contract case and physical run, locate the result and explain its limitations.

## During the event

Compare the deterministic reference policy, a basic tool-using LLM, and an LLM with explicit planning/verification/recovery. Add one ablation to identify the contribution of feedback or verification. Do not attribute automatic skill-level recovery to the LLM.

| Track | Deliverable |
|---|---|
| Agents | Agent connector including bounded scientific measurement access, planning and recovery |
| Simulation | Stable execution, failure injection and physical validation of selected cases |
| Evaluation/science | Frozen comparison, information-boundary audit, metrics and provenance |
| Demo/integration | Visible plan → action → failure → recovery → measurement → scored recommendation |

Day 1: complete one LLM-driven materials campaign and establish the basic comparison.

Day 2: execute the fixed comparisons, investigate failures, physically validate representative cases, freeze code and produce the submission. Reserve the final working block for packaging; stop adding features.

Use contract runs for breadth and physical runs for selected cases. Label those evidence modes separately. Decide run counts after measuring throughput; do not promise statistical power from a handful of seeds.

Report completion/recovery rates, unsafe and rejected actions, scientific recommendation quality, experiment use, wall time and tokens. Log model/version, agent configuration, seed, simulator/code revision and source hashes.

Completion gate: a recorded and reproducible LLM-controlled campaign with a meaningful failure/recovery, a scientific conclusion and an honest comparison against the basic agent.

## Defer

Mobile manipulation, arbitrary layouts, full scientific surrogates, learned low-level control and a comprehensive equipment catalogue remain later research tracks. Preserve extension interfaces without making these hackathon acceptance requirements.

## Event information and unresolved rules

Checked 2026-10-20: the [current agenda](https://llmhackathon.github.io/agenda/) states October 21–22, 2026, with a common deadline of October 23 at 00:00 UTC (01:00 Europe/London). It describes a video up to four minutes and a write-up up to one page.

The [submission page](https://llmhackathon.github.io/submission/) still states a September deadline and a two-minute video. Resolve this conflict and prepared-code eligibility through current organizer announcements before submission. No organizer confirmation is recorded here. No public posting or repository publication is authorized by this document.
