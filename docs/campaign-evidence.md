# Campaign implementation and evidence

Status on 2026-10-19. See the [v1 contract](benchmark-contract.md) for information boundaries, frozen evaluation cases, failure taxonomy and permitted claims. These are executable benchmark adaptations of published experiments. Contract checks validate orchestration, not contact physics.

## Software and fixed-case matrix

`reports/campaigns/contract-matrix.json` records 14 passing contract cases: six materials cases, four biology cases and four semiconductor cases. `python3 scripts/run_campaign_contracts.py` reproduces the matrix using the pinned local data. The regression suite has 49 passing tests, including bounded measurement paging, invalid controls, repeated-read rejection, source integrity, wrong units, action budgets, occupancy and downtime.

The policies are deterministic references using public observations. These results are **not LLM benchmark scores**. Materials relative simple regret ranges from 0 to approximately 0.132 despite successful operation, illustrating why scientific performance is reported separately.

## Materials

`python3 scripts/run_materials_campaign.py` runs eight selections from a 12-candidate recorded library, executes each workflow, retrieves the mass and force trace, analyzes peak force and acquisition duration, and recommends the best measured J/kg result. The reference acquisition policy takes the first eight candidates.

The [BEAR source](https://doi.org/10.1126/sciadv.aaz1708) author-reported absorbed energy is used for the objective. Machine-displacement integration is a separate diagnostic, not asserted specimen toughness. The archive and parameter table are checksum-pinned. Geometry is a handling proxy; fracture is not simulated. Experimental-campaign splits separate measured replicates, not unseen geometry families.

`reports/campaign-physics/materials.multi.environment-301/episode.json` records two distinct specimens transported through balance and compression stations to separate archive slots, with contact monitoring and collider clearance enabled. Both completed. This proves that configured route and seed, not arbitrary layouts. The adjacent gzip contains the full trace. The full eight-experiment physical campaign also passed: `reports/campaigns/materials-development-401-physics.json`. All eight trials completed, with 56 placement checks and zero unintended contacts; the analysis and final recommendation were correct for seed 401. Support-force mass readings agreed with assigned masses to a maximum relative error of 1.44e-7 (`materials-physical-consistency.json`). This is simulator consistency, not calibration of a real balance. Each candidate is explicitly provisioned by a cell reset. Reports labelled `contract` remain nonphysical evidence.

## Biology

The prepared-plate campaign runs ORI, AB and PS, handles a scheduled reader outage, and ranks 237 released formulations using a common ORI reference denominator and each lysate's own background. Source-rejected values remain excluded; ambiguous processed-table well mappings remain unassigned. The evaluation configuration substitutes DH5 for PS and extends the outage; it passes contract execution and physical evaluation at seed 907, with zero unintended contacts, one placement recovery and two outage waits. See [the hardening record](hardening.md).

[Supplementary Figure 4b](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7170859/supplementaryFiles) distinguishes local and global normalization. Control-bearing files are pinned to author repository revision `52816965250802a9243183ee391da7c09f08f069` and checked by SHA-256. The supplementary preliminary calibration describes overnight reactions; it does not establish a duration for every selected table. The configured 18,000 seconds is explicitly a benchmark scheduling assumption, with no timing-dependent yield inference.

The scorer checks normalized yields, ranking, propagated standard errors and recognition of missing replicate evidence. Local normalization reproduces all four released tables to their rounding. Delta-method standard errors include control variance and shared-background covariance; small-n interval coverage and batch effects remain unvalidated. Both configurations identify two formulations needing independent repeat data under the benchmark's fewer-than-three rule. A re-read cannot supply an independent replicate.

`reports/campaigns/biology-501-physics.json` records the physical development campaign. The final rerun completed with zero unintended contacts, one recovered placement rejection and one outage wait. Normalized-yield and uncertainty RMSE were zero, ranking was correct, and both required repeat requests were identified without false requests. Earlier exploratory IK and placement failures are retained with their own traces; images alone do not demonstrate completion.

## Semiconductor

The [authors' OSF release](https://osf.io/sdy7k/) supplies 3,025 gain measurements across 34 compositions for the [published task](https://arxiv.org/abs/2411.09892). The importer verifies the file checksum and preserves recorded positions. Literal escaped separators in the CSV are handled explicitly. Its `Index` is shared by positions of a composition; measurements use composition plus row ordinal.

`assets/probe_fixture.usda` is an original driven XYZ/yaw fixture with four independent spring tips. Tip spacing, radius and travel follow the [Ossila soft probe specifications](https://www.ossila.com/products/four-point-probe-head); the linear preload model, frame, masses and gains are engineering assumptions. The physical test in `reports/probe-contact/acceptance.json` passed nominal, retracted, edge and recovered cases. Nominal forces are approximately 0.383 N per tip at 0.617 mm spring travel. At the edge two tips lose film contact and acquisition is rejected.

The campaign backend measures contact, position tracking and recovery. It uses a synthetic circular film and rescales source XY to an 8 mm square. It does **not** reconstruct source geometry/calibration. [Calibration notes](semiconductor-calibration-notes.md) distinguish the recovered training parameters from the still-unverified CSV registration. The release has no raw dark/light I/V traces or true film masks; paired acquisition is an interface state contract, not electrical physics. Films are provisioned externally.

`reports/campaigns/semiconductor-701-recovery-physics.json` is the physical demonstration. The final physical rerun recovered from one rejected contact, measured 18 positions, predicted 251 unmeasured positions with RMSE 0.052924, and selected the correct film. Its analysis uses nearest-neighbor interpolation. The recorded-data provider never invents measurements at arbitrary positions. Contract cases achieve RMSE 0.053–0.105 and select the correct mean-gain film for these four cases; this does not establish generalization to unseen compositions.

## Negative physical acceptance

- `reports/physical-gates/clearance.json`: loading zone clear before entry, occupied by hand/fingers during entry, clear after withdrawal. Uses actual robot colliders.
- `reports/physical-gates/orientation.json`: a 30°-yaw specimen fails a 5° tolerance despite positional support.
- `reports/physical-gates/drawer.json`: injected obstruction prevents closing; measured 60 mm residual opening is rejected.
- `reports/campaign-physics/materials.collision-negative.environment-311/episode.json`: an intentionally unsafe route produces hand/compression-base contact and is terminated. Its `failed` workflow status is the expected negative-test outcome, not a nominal success.

Moving robot links, hand and fingers are monitored against scene bodies and self contacts; intentional finger/sample grasp contacts are exempt. The fixed base is not contact-monitored. Loading-zone overlap is a current-state gate, not continuous swept-volume planning. Orientation is measured at placement. Discrete-event waiting advances the instrument clock without simulating hours of thermal or electrical physics.

## Reproduction

Install Isaac and fetch data as described in the earlier [materials](materials-episode.md) and [biology](biology-and-agent-evaluation.md) guides. Semiconductor data can be fetched with `python3 scripts/fetch_semiconductor_data.py`. Raw source datasets remain excluded from Git. Then:

```bash
python3 -m unittest discover -s tests -q
python3 scripts/run_campaign_contracts.py
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python -u scripts/run_multi_episode.py
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python -u scripts/run_materials_campaign.py --physics
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python -u scripts/run_biology_campaign.py --physics
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python -u scripts/run_semiconductor_campaign.py --physics --contact-fault
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python -u scripts/run_physical_gates.py --case clearance
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python -u scripts/run_physical_gates.py --case orientation
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python -u scripts/run_physical_gates.py --case drawer
```

Run GPU jobs sequentially. Read the saved result: simulator shutdown can return exit code zero after a harness failure. Recent campaign traces include run-start source hashes and configurations. Legacy exploratory evidence may predate these manifests.

## Remaining limits

No validated biochemical, fracture or electrical surrogate; no independent-repeat generation; no source-calibrated semiconductor geometry; no general route planner or mobile platform. The three new campaigns still need a comparative LLM evaluation, learned-policy adaptation and broader physical seed/layout coverage. The existing earlier single-plate LLM/RL results are not transferred to these campaigns. See the [preparation checklist](preparation-workplan.md) for outstanding gates.
