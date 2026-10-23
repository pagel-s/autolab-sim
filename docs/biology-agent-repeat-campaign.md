# Agent-selected independent biology repeats

On 23 October, managed owner **048** made its first two actual local 30B calls
and selected **prepare independent plate**. Its explanation discussed comparing
the source-leading formulation against fresh simulated observations and stated
the biological limitations. The choice was not substituted or repaired.
`reports/biology-agent-request-review-001/qualification.json` independently
verified **54 checks** of the completed request, actual native inference wire,
original source/physical linkage and exact live supervisor generation. It
explicitly reports **zero completed new physical preparations**. A subsequent
physical design review found overlapping unused racks in that inherited
multi-plate layout. Exact owner **048** was deliberately interrupted before
physics; its owned child exited and cleanup was independently checked. The
request and the interrupted attempt remain preserved.

Fresh owner **053**, `biology-agent-repeat-002`, uses the clean four-station
layout/motion already exercised by optical attempt 002. It makes a **new actual
model request** and waits behind exact owner **047** only if a new preparation
is selected. The old choice is not reused. Fresh physical execution and the
complete adaptive campaign audit remain pending.

The fresh local model subsequently requested an independent plate in two new
actual calls. `biology-agent-request-review-002` verified **57 checks** of that
new request, process identity and the corrected frozen configuration. It still
reports zero completed new physical preparations while waiting for owner 047.

The new campaign makes experimental repetition an actual agent decision. It is
separate from the completed reference plate-handling episodes and from the
finite recorded optical-scan provider. It does not repair the endpoint model's
failed empirical prediction screen.

`scripts/run_biology_repeat_agent.py` uses the existing local native CPU model
service. The first observation is the AB source plate actually released by
`biology-fresh-repeats-002/episode-0.json.gz`. The independent assessor reconstructs
that observation from both the physical episode and the checksum-pinned original
author table. The starting observation remains one existing recorded source
plate, with zero new independent preparations.

At each decision the model explains its experimental choice and selects a tool
in a second actual inference call. Both calls preserve their exact public
observation, native token response, template, model/process identity and decoding
settings. There is no injected next step, retry, substituted choice or fallback.
All menu entries remain selectable, including unavailable entries; such actions
produce recorded refusals and consume an action.

| Tool | Consequence |
| --- | --- |
| Prepare independent plate | Spend one of two prepared-plate units. Execute a fresh Isaac plate-handling episode through incubation, fluorescence and archive. Release new simulated endpoint observations only after the completed owned worker and independent physical checks pass. |
| Reread cached observation | Return the same completed result. Creates zero preparations and zero acquisitions. |
| Analyze preparations | Normalize each plate to its own background/reference controls, then compute the mean and descriptive variation across distinct prepared-plate identities. |
| Finish unresolved | Stop with no empirically trusted biological recommendation. |
| Finish provisional simulation ranking | After at least two preparations and an up-to-date analysis, report an explicitly conditional simulation ranking. No empirical recommendation is issued. |

The initial budget is two simulated prepared plates and eight decisions. The
agent can stop without requesting a repeat, spend its actions on cached reads,
select a refused action, or fail physical qualification. Those outcomes remain
visible. No additional plate is inserted to guarantee a successful demonstration.
The compact model observation shows the eight highest observed means and the
total formulation count; complete observations remain in the evidence files.

The physical worker uses the existing fixed-arm scene and reference contact
skills. The agent chooses the experiment, while the robot controller executes
the requested handling. This is not general robotic liquid preparation, mobile
biology operation or a learned manipulation policy. Each request gets a fresh
prepared-plate simulation episode. Its endpoint values come from the unchanged
`source_conditioned_lognormal_endpoint_v1` sampler with authored batch CV 0.08
and noise floor CV 0.02. Repeating a result never resamples it.

The assessor separately requires actual bilateral contact grasps and three
transfers, driven reader/incubator drawers, monitored unintended contact at the
unchanged 1 N limit, clear supported placements, one completed reader job and
the exact public result. The fresh design replaces the initial absolute 0.5 N
support threshold with predeclared **90–110% of the plate's configured weight**.
It captures the actual body mass and scene gravity, every station support
channel, released finger forces/open positions and body velocities. Other
station/finger forces must each stay within 1% of the plate weight; public
custody must be released and the robot clear. These are declared numerical
consistency tolerances, not empirical sensor calibration.

`reports/biology-support-layout-review-001` binds the original USD and archived
physical records. The old input rack floors overlap by 20 mm and the old output
rack floors by 80 mm. Three old archived plates recorded only about 16% of the
0.73575 N plate weight on the named output support. The clean four-station
optical run recorded essentially full weight. The old complete cross-support
force distribution was not recorded, so load sharing is a plausible mechanism,
not a proven causal diagnosis. No old evidence or qualification is rewritten.

The worker writes its physical completion receipt before closing the SDK. The
parent checks the exact owned worker exit and receipt before releasing the
measurement. The final independent audit replays the agent tool ledger, checks
all and only requested preparations, reconstructs the unchanged sampler's raw
values and distinct identities, checks physical evidence and verifies the actual
native inference wire. An integrity pass is not useful experiment design,
calibrated uncertainty, empirical biological prediction or discovery.

Within-plate control uncertainty uses the same shared-background delta-method
description as the earlier control calculator. Across-plate standard deviations
and standard errors are descriptive. No calibrated confidence interval or
independent lysate-batch identity is claimed. Kinetics, liquid physics and a
temperature-response model remain absent. The existing matched-panel coverage
failure is disclosed to the agent.

## Run and inspect

Use fresh output directories, the approved Isaac runtime and the existing GPU
lease. The local model is CPU-only, and its initial decision is made before the
optional GPU dependency wait. If it requests a preparation, only then does the
campaign wait for the exact recorded process generation and launch its worker.

```bash
taskset -c 16-31 vendor/IsaacLab/.venv/bin/python -X faulthandler -u \
  scripts/run_owned_command.py --output reports/biology-agent-owner-local-001 -- \
  vendor/IsaacLab/.venv/bin/python -X faulthandler -u \
  scripts/run_biology_repeat_agent.py \
  --service reports/local-cpu-quant-agent-002 \
  --output reports/biology-agent-repeat-local-001
```

For the fresh declared managed run, owner **053** follows exact owner **047**. Files
are captured before the first inference. While this campaign is live, do not
edit its captured source dependencies. A queued request does not qualify fresh
physical repeats.

Inspect `agent.json` for the actual observations, choices and responses;
`inference/call-*/record.json` for native calls; `preparations/preparation-*/`
for request, owned exit/log, pre-shutdown receipt, episode, native frames and
independent physical assessment; and `qualification.json` for the terminal
cross-stage audit. The run is not complete unless that terminal audit exists.

The immutable prefix review can be reproduced while an exact owned campaign is
waiting at the first request, using a fresh review output:

```bash
vendor/IsaacLab/.venv/bin/python scripts/review_biology_agent_request.py \
  --campaign reports/biology-agent-repeat-002 \
  --owner reports/development-owned-qualification-053 \
  --output reports/biology-agent-request-review-local-001
```

That review requires the real host process identities; it neither starts physics
nor turns a queued request into an executed experiment.

Eleven focused CPU tests currently exercise unchanged cached reads, finite
budgets, distinct preparation identities, same-recipe controls, analysis
invalidation after a new plate, invalid controls, source/public reconstruction
and retained physical mutations, lightweight mass scaling, release failures and
the four-station configuration. The complete biology-specific suite passed 54
tests. They do not substitute for the new campaign's actual inference and
physical execution.
