# Full research expansion — execution tracker

Updated 2026-10-20. User authorized all remaining work, including the larger
mobile and scientific-process extensions. This is the maintained work tracker;
the native goal remains an older usage-limited instrument-library goal and its
API cannot edit that objective. Do not mark it complete to bypass that limit.

| Work package | Current evidence / remaining acceptance |
|---|---|
| Full-cell rehearsal | Agent-chosen GPU diagnostic batch executed; exported public planning brief completed a real fixed-arm run: 31 calls, 48,760 physics steps, correct source ranking, no unintended contacts (`full-cell-materials-20261020T180228Z-bc6c53`). This is subtask rehearsal, not robot trajectory rehearsal. |
| Main comparison | A second, scientifically consequential 12-episode specification is frozen at `benchmarks/full-cell-measurement-validity-v1.json`; the earlier engineering specification is retained. Batch `validity-20261020-v1` completed all 12 episodes: 0/4 scientifically valid in each condition; repetitive diagnostics exhausted budgets. Four agent-selected GPU rehearsal batches ran. No rehearsal benefit demonstrated. Both use matched 64 total planning+execution calls, 384 output tokens per call. Still not a powered scientific rehearsal-benefit study. |
| Stronger scientific challenge | Full-cell shared-support qualification passed: accepted settled placement read 1.690 g versus 2.496 g true; withdrawal restored 2.496 g. Agent diagnostics and stale-reading lineage are implemented. New source pairs, mass constraints and uncertainty-aware conclusions remain open. |
| Biology | Public control-normalization calculator and agent top-candidate/repeat-policy submission implemented. Physical run completed (47 calls, 64,960 physics steps, no unintended contacts), but the LLM selected the wrong top candidate and omitted required repeat requests. Scientific score failed. Top-ten shortlist is explicit calculator assistance. |
| Robustness | Frozen clear/shared support and swapped source assignments completed; broader layouts and fault families remain. |
| GPU rehearsal | One real agent-selected four-fixture batch executed. Two planner attempts retained; first emitted invalid tool arguments. Four physical Franka arms now pass independent bounded joint trajectories over two resets with gravity enabled (`parallel-arms-001`, about 2,347 environment-steps/s excluding startup). Complete manipulation/laboratory trajectory rehearsal remains open. |
| Cosmos + baseline | Native Cosmos3-Edge GPU inference completed without Docker or a token. Free-form modes failed the requested schema (reasoning mode also exhausted 384 tokens). A separately frozen, matched three-choice probe completed for Cosmos/Qwen × instrument/vision: all four conditions abstained on 6/6 views. Two underlying scenes; no advantage demonstrated and no active diagnostic executed. |
| Arena | Native install and upstream 20-step smoke passed. Our contact task built/reset/stepped through Arena at 4, 16 and 64 environments with two negative/positive resets each. At 16/64: 1,087/2,562 environment steps/s excluding startup/build. Explicit v3 tensor and normal-contact APIs required. A batch instrument-command adapter and scientific freshness/acceptance termination now pass 16 environments with two resets (`arena-scientific-001`), including automatic-reset lineage clearing. Robot embodiment, per-environment policies and standard evaluator packaging remain. |
| Benchmark artifact | Video + decisions and atomic live snapshots implemented; paired intervention dataset, frozen analysis and publication package remain. |
| Mobile platform | Wheel-driven transport and docking passed earlier controls. A single-articulation mount fixes measured rotational slip. Docked-reset transfer 015 passed: 10.6 cm lift, 2.6 mm deposit error, bilateral finger contact and correct tray load. Full-route attempts 016/017 hit bench-clearance failures; 018 passed the approach but failed arm tracking. Full-route 019 passed all four waypoints, docking (4.3 mm / 1.0 degrees), physical grasp, 10.6 cm lift and deposit (2.2 mm error), with zero measured bench contact. LLM command selection is implemented and queued for physical evaluation. No general navigation, learned controller or full-room workflow claim. |
| Scientific process | Warp 1-D linear-elastic bar provider passed analytical displacement, energy, mesh convergence and validity-domain checks on GPU. Not experimentally validated, nonlinear mechanics or robot-coupled sample physics. |
| Viewing | Actual autonomous camera frames + current decisions at `http://127.0.0.1:8785/?view=live`; replay retained. Human console is stopped while experiments own the GPU. |
| Reproduction / submission | An evidence figure, visually checked one-page PDF draft and 3:57 captioned working reel are built. Command preflight is available; other-machine reproduction, final results/narration and public submission remain. |

## Latest user priority — runnable setup for 21 October

Presentation video and figure production are deferred. Existing drafts are historical working artifacts; do not spend further validation time polishing them. Preserve raw simulator evidence needed to inspect experiments.

Acceptance target: reproducible development and experimental commands, all stretch features tested, and an end-to-end full-lab integration run. Component checks alone do not qualify an integrated stretch feature. Explicitly retain open integration gates for mobile manipulation plus scientific measurement, full-robot rehearsal, active perception, per-world Arena agents, and coupling the numerical process provider to laboratory actions. Implementations for same-world mobile science, full-cell process coupling and full-workflow robot rehearsal are now in queue v5; they remain pending until runtime evidence passes.

Figure concept for tomorrow (record only; do not build now): many parallel laboratory visualizations with slightly different configurations, experimental layouts and expert/agent setups, accompanied by result panels. Aim for a visually striking comparison grounded in actual recorded configurations and outcomes.

## Execute the queued work

`run_expansion_batch.py` owns the GPU sequentially: mobile qualification, a biology
run, then twelve materials runs with independent planning processes. Inspect its
`reports/expansion/<batch>/status.json` and per-job logs. It retains failed jobs and
continues independent cases. Agent failures are outcomes, not successful benchmark
results. Never change the frozen spec while its batch runs.

The public planning record excludes private GPU force audits and final-world
parameters. Rehearsal geometry/distribution is authored development data. An
execution brief is model output and can be wrong: it is not a recovery controller.
The current planner's interpretation of small force fluctuations is questionable;
retain it and evaluate the resulting actions rather than rewriting its answer.

A scripted full-cell support-recovery positive control reached final archival placement but failed physical placement verification (`reference-cell-support-001`). Its video/error are retained. The revised reference policy, with one explicit recorded re-pick/place retry, passed in `reference-cell-support-002`: physical completion, both masses within 0.00002% of ground truth, correct ranking and zero unintended contacts. This is a deterministic engineering positive control, never an LLM fallback.

Evidence-history development attempt 001 hit a relative-output-path report bug after repeated weighing actions; it is an infrastructure failure, not another completed comparison. The runner now resolves output paths before writing video references. Clean rerun `full-cell-history-development-002` completed and saved correctly: 64 calls exhausted in repeated weighing, with physical and scientific completion both false. Evidence history alone did not resolve the loop.

The larger local-model experiment is being prepared with pinned Qwen3-14B weights and isolated NF4 inference. The remote transport now supports both planning and execution. The checkpoint is downloaded and its local endpoint has passed actual constrained inference. Coexistence with one Isaac app measured 13,150 MiB total GPU use. The frozen comparison completed all 12 cases: each condition achieved 3/4 operational completions and 1/4 scientifically valid completions. Four agent-selected GPU diagnostic batches ran. Shared-support episodes accepted biased masses; three clear-case episodes failed motion checks. No rehearsal advantage was demonstrated. Biology selected the correct top candidate but omitted required repeat requests, so its scientific score failed. A separately specified bounded-thinking follow-up is queued after the non-thinking batch and LLM mobile run.

Mobile mount diagnosis: the single-articulation design in attempts 009/010 eliminates measured relative rotation and keeps mount translation error below 0.1 µm. Those initial attempts failed a 24 mm TCP tracking check. Subsequent servo qualification 015 passed the docked transfer; full-route qualification 019 subsequently passed.

Software validation: 137 regression tests passed with localhost sockets enabled. A subsequent targeted test also passed for the mobile scientific-score edge case: physical failure cannot retain a scientific-success label. The new launcher’s GPU-ownership guard was exercised against the actual running queue and correctly refused to start another experiment. Physical stretch acceptance is still determined by the queued run artifacts, not these software checks.
