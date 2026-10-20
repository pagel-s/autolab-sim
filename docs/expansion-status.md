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
| Mobile platform | Three wheel-driven waypoints passed with all-base-body bench contact checks; failed joint-geometry and sensor attempts retained. A freely supported 75 g payload also passed transport (`reports/mobile-payload-001`). Payload docking passed at 4.67 mm / 0.998 degrees. Mounted-arm attempt 006 passed three waypoints, 3.57 mm / 0.90 degree docking and small joint motion with 4.2 µm base drift; attempts 001–005 are retained failures. Pickup/deposit attempts 001–008 failed. New telemetry shows rotational error at the inter-articulation mount despite stable chassis position; attempt 006 did not test this invariant. A single-articulation mount and explicit relative-pose gate are now under test. Loading/unloading and obstacle planning remain. Use attempt 006 for the transport video; its camera framing was visually checked. Older mobile recordings are overly zoomed. |
| Scientific process | Warp 1-D linear-elastic bar provider passed analytical displacement, energy, mesh convergence and validity-domain checks on GPU. Not experimentally validated, nonlinear mechanics or robot-coupled sample physics. |
| Viewing | Actual autonomous camera frames + current decisions at `http://127.0.0.1:8785/?view=live`; replay retained. Human console is stopped while experiments own the GPU. |
| Reproduction / submission | Other-machine reproduction, results figure, four-minute video and one-page write-up remain. |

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

The larger local-model experiment is being prepared with pinned Qwen3-14B weights and isolated NF4 inference. The remote transport now supports both planning and execution. The checkpoint is downloaded and its local endpoint has passed actual constrained inference. Coexistence with one Isaac app measured 13,150 MiB total GPU use. The frozen comparison is not yet complete and there is no evidence of improvement.

Mobile mount diagnosis: the single-articulation design in attempts 009/010 eliminates measured relative rotation and keeps mount translation error below 0.1 µm. The full pickup still fails a 24 mm TCP tracking check; cause investigation remains open. No specimen transfer is qualified yet.
