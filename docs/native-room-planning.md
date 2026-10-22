# Model planning in furnished spatial-material laboratories

Updated 22 October 2026. The first real-model campaign completed with two unscored budget failures and 106 passed integrity checks. No scientific completion or rehearsal benefit is claimed.

## What this connects

`scripts/run_room_plan_campaign.py` connects a cached local model to the full furnished laboratory and its online Newton 3D compression instrument. This is not the earlier small mobile-cell provider. The workflow has four connected ports, detailed instrument interlocks/readouts, physical specimen custody, force-based weighing, porous BCC/Schwarz-P specimens and native cameras.

The model authors its initial plan and decides whether to spend one independent physical rehearsal. Only released development observations can reach a revision call. The final plan is executed unchanged in separately frozen evaluation cases and a separately frozen room layout. There is no automatic repair, required diagnostic sequence, substituted command, retry or model fallback. A refusal consumes a command. A refused final acceptance can exhaust the budget without completing the experiment.

One procedure is shared across the independently controlled native worlds. This does not demonstrate independent scientific actors per room, learned manipulation, model control of motor trajectories or useful visual diagnosis. The model is text-only; the observer's evaluator reports/cameras are human access, not model inputs.

The scientific target is recoverable elastic strain energy per measured mass at 8% compression. Printed-lattice compression and Schwarz-P geometry are grounded in [Liu et al., Nature Communications 2024](https://www.nature.com/articles/s41467-024-47089-8). Our geometry, loading, synthetic constituent material and numerical regime are authored approximations, not a reproduction or experimentally calibrated predictor. Handling remains a rigid envelope; the loaded instrument owns the separate deformable process.

## Run

The required software, checkpoint cache and simulator EULA are already prepared on this workstation. Start one campaign under the shared GPU lease:

```bash
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python -u \
  scripts/run_room_plan_campaign.py \
  --checkpoint 4b --output reports/native-room-plan-campaign-my-run
```

Use `--checkpoint 14b` for the other explicitly pinned local checkpoint. There is no download or implicit fallback. Use a fresh output directory. The observer can stay open; the owned model service and SDK use the GPU sequentially. Check process identity before assuming a run stopped or starting a replacement.

The defaults are:

- Development: physically qualified `native-detailed-room-template-003`, with `configs/experiments/room-plan-development.json`.
- Final evaluation: physically qualified `native-room-variant-distributed-template-004`, with `configs/experiments/room-plan-evaluation.json`.
- Both phases have two independently identified support cases, one per explicit architecture. Cases, scenes, task and coordinator sources are frozen before the first model call. Hidden masses, case assignments, support offsets, evaluator scores and true poses are excluded from model prompts.
- The command budget is exactly the length of the submitted plan, at most 20. The ordinary session's 180,000-step physics cap remains in force; not every syntactically valid long route is qualified to fit it.

New scenes must match the exact scene/network bytes of a completed full-room qualification. The public device task must remain common across the two layouts. Arbitrary arrangements are not automatically supported.

## Independent evidence

`room_plan_audit.py` assesses native session ownership, exact commands, public contexts, custody, stable acquisitions, fresh measurement lineage, geometry-derived mass/inertia, actual job loading and guards, independent 3D energy, trace provenance, native applied mesh/readout/camera evidence and terminal rewards. It does not require the agent to choose the reference procedure. Valid, invalid and unscored outcomes are counted separately. A numerically valid experiment at a different strain can fail the separately reported task objective.

`room_plan_campaign_audit.py` rechecks physical evidence and binds it to the actual raw model reply, recorded prompt, local service responses/token counts, checkpoint/source identity, owned shutdown, frozen independent inputs and ordered model/physical phases. Source-bound inference transport records the exact public prompts; the existing service journal records generated responses and usage rather than duplicating prompt bodies.

The new physical-plan auditor passed 83 checks on unchanged completed distributed-room evidence. Eight qualification probes passed, including rejection of changed commands, evaluator leakage, fabricated energy, stale acceptance, unsupported grasp and changed requested strain, with original files unchanged. Auditor development attempt 001 is retained: it incorrectly required bit-identical decimal/SDK dimensions and expected mesh-state fields in panel-only records. The corrected audit uses tight dimension tolerances and the actual distinct capture schemas; scientific/physical acceptance limits were not relaxed.

Software qualification `native-labs-software-056` passed 402 tests before launch; qualification 057 renewed all 402 on the final readiness-gate revision. Undefined-name and both modified viewer JavaScript syntax checks passed. These checks do not substitute for a completed new physical/model campaign.

Readiness separately tracks `furnished_room_real_model_plan_execution` and `furnished_room_model_selected_rehearsal_revision`. The first can accept honestly audited invalid/unscored outcomes; the second requires actual selected rehearsal, revision and two valid target-strain evaluation episodes. The first passed under the campaign's recorded source; the second did not. Its readiness snapshot was preserved before the heterogeneous runtime revision; source changes can reopen gates. Use `--room-plan-campaign` to explicitly select later evidence; do not relabel a direct run as rehearsal.

## Current execution and viewing

`native-room-plan-campaign-001` completed after starting at 10:05 UTC on 22 October. The pinned 4B model authored eleven commands and declined rehearsal (773 input / 220 output tokens, 3.38 s inference). Both rooms reached and ran the real 3D instrument. Its second support withdrawal invalidated the fresh mass; acceptance was refused and both budgets exhausted. There were zero valid/invalid accepted conclusions and two unscored outcomes over 68,880 shared physics steps, with zero monitored robot/workstation contacts. The physical audit passed 87 checks and campaign audit passed 106. SDK/model ownership closed normally. No repair was inserted: scientific completion failed while execution integrity passed. This cannot establish selected rehearsal use.

[Open the actual full-room model run](http://127.0.0.1:8788/?view=nativeLabs&native=reports%2Fnative-room-plan-campaign-001%2Ffinal-execution%2Fsession%2Fphysical). The observer shows model rationale as an unverified statement, exact submitted actions, room cameras and eventual evidence. On completed instrument jobs, **Orbit this actual instrument job in 3D** opens exact solver snapshots. A progress file alone never proves liveness; a completed process does not establish scientific success.

Agent-selected rehearsal/revision, scientifically useful autonomy, full mobile Arena integration, Cosmos recovery, richer instruments and biology/material extensions remain active. [Heterogeneous rooms](heterogeneous-native-labs.md) passed native scene/body qualification; their complete four-room workflow is running and unqualified.
