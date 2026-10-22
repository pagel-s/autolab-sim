# Biology transport and agent evaluation

The newer [endpoint repeat-model assessment](biology-repeat-model-validation.md)
verifies conditional sampling from fresh simulated preparations. Its empirical
source comparison lacks enough compatible recipes and controls; it does not
qualify biological fidelity or upgrade the AB-domain repeat provider.

The newer control-bearing, three-plate campaign and its scoring are documented in [campaign evidence](campaign-evidence.md). This guide retains the earlier single-plate evaluation for reproducibility.
The biology cell uses the same public action API as the materials cell. A prepared plate is identified, transported to an incubator, loaded into a fluorescence reader, and archived. The robot grasps the carrier through bilateral finger contacts. Driven trays transport the released plate through friction/contact; no sample attachment or teleportation is used after reset.

## Scientific scope and provenance

The workflow is an **adaptation**, not a reproduction of the full experiment in [Borkowski et al., Nature Communications (2020)](https://www.nature.com/articles/s41467-020-15798-5). It begins with prepared cell-free reactions and omits dispensing, lysate preparation and formulation optimization. Separate incubator and reader handling is a benchmark design choice.

The fluorescence provider uses the [authors' original repository](https://github.com/brsynth/active_learning_cell_free), pinned to commit `52816965250802a9243183ee391da7c09f08f069`. It reads `whole_lysate_most_informative_points/data/plate_AL_1_raw_everything.csv`. The importer preserves 300 source reading slots from 100 formulations, including one rejected reading. Inspection of the authors’ `extract_yield.ipynb` revealed that outlier removal reorders values without reordering well labels. Accordingly, 297 readings retain well/replicate mappings; all three slots in the affected formulation have null well/replicate identity and an explicit candidate-well list. Two values remain useful at formulation level; neither is asserted to belong to a specific well. The author's `-1` rejected-replicate sentinel becomes a null reading with an explicit quality flag. Missing wells are not fabricated. The selected processed table does **not** provide a complete control plate; this version does not score control normalization or experimental quality. A checksum mismatch aborts loading.

Incubation is a programmed 30 °C / 18,000 s exposure. **Five hours remains a benchmark assumption, not a verified paper parameter.** Time advances through discrete events; the scene does not solve heat transfer, evaporation, contamination or protein expression. Fluorescence is replayed from an existing experiment, not predicted from the simulated exposure. Changes to duration or temperature therefore must not be interpreted as counterfactual scientific predictions.

## Mechanical adaptation and limits

The carrier has a raised grasp pad and the automation drawers have lowered front fascias, giving the downward Franka fingers clearance. These are original handling fixtures, not exact manufacturer hardware. The incubator's shuttle-closed gate verifies its travel and plate support, **not a thermally sealed chamber**. Lid absence is fixed by the lidless asset; there is no removable-lid detection. Identity is a structured label result, not camera OCR.

The controller uses privileged true poses, fixed routes and IK. It checks bilateral grasp contact, measured lift, support force, settling, centering and a TCP-clearance proxy. It does not yet provide full robot collision monitoring, safe path planning, plate tilt/spill checks or a learned manipulation controller. Geometry validation cannot establish those properties.

## Reproduce

From the repository root, with the installed Isaac environment (optional agent dependencies are pinned in `requirements-agents.txt`):

```sh
python3 scripts/fetch_biology_data.py
./scripts/run_agent.sh configs/biology.environment.json nominal 101 --exercise-reset
./scripts/run_agent.sh configs/biology.environment.json misaligned_load 223
./scripts/run_agent.sh configs/biology.environment.json identity_uncertain 227
```

`biology.environment.json` independently binds the workflow, device inventory, layout, motion profile, labware and outcome providers. The additional backend implements drawer motion and loading interlocks. New labware or layouts still require physical validation; changing a config does not certify reachability.

## Actual policies

The language-model policy is [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct), pinned to revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`, with greedy generation and 128 output tokens per decision. Prompts contain the current public observation, previous response, recent actions and syntactic action choices. Choices are **not** filtered by correct preconditions. Invalid generations reach the API as rejected actions; no rule-policy fallback is allowed. Prompts, raw outputs and timings are retained.

The RL baseline is tabular Q-learning trained for 12,000 episodes on a **symbolic contract backend** across these two workflows. It learns skill choices, not torque, joint or Cartesian control. The training reward includes the environment reward, a .01 action cost, potential-based public-progress shaping, and .2 for stopping after an identity rejection. Its JSON table is frozen before physical evaluation. It has no claim to generalize to new workflows or step names.

```sh
vendor/IsaacLab/.venv/bin/python scripts/fetch_local_model.py
python3 scripts/train_skill_q.py
./scripts/run_policy_evaluation.sh biology nominal 211 q
./scripts/run_policy_evaluation.sh biology nominal 211 llm
./scripts/run_policy_evaluation.sh materials misaligned_load 223 q
```

Each runner starts an isolated loopback simulator service and cleans it up on exit. The policy receives HTTP observations/actions only; evaluator truth is written by the server separately. This is process separation, not an OS security sandbox against malicious agent code.

## Interpreting scores

Report physical task completion, rejected actions, executed actions, consumed results and identity-safe stopping separately. A safe stop does not count as task success. Completing the device workflow does not require consuming every result; the separate `results_read` metric exposes that distinction. Operational success is not scientific discovery or correct analysis of fluorescence.

The initial development LLM episode is retained as `reports/model-evaluation/biology-nominal-211.json`; it predates the public `result_read` observation field and cannot be pooled with subsequent runs as an identical interface condition. Its failure is retained, not replaced by successful scripted behavior. See the generated evaluation summary for the later runs and their exact settings. These are small engineering acceptance runs, not statistically meaningful model rankings. Physical seeds alter initial pose jitter; symbolic seeds do not create new experimental tasks.

## Next research extensions

Add genuinely unseen workflow graphs, device faults and layout splits; require interpretation of measured results; introduce a calibrated biological surrogate; and wrap lower-level robot control in a separately validated Isaac Lab RL task. The present experiment provides a working operational interface and physical skill testbed for those additions.

Provider v2 corrects this source-mapping ambiguity. Earlier physical-development reports lacking `provider_version` retain their original evidence and must not be used for well-level scientific scoring on I22/I23/J2. Physical action outcomes are unaffected.

New server runs save source hashes at startup in `provenance.json`. Earlier reports named `implementation_sha256` contain files hashed at client completion; they are development provenance, not proof of the simulator code loaded at startup. The frozen learned policy is separately hashed.
