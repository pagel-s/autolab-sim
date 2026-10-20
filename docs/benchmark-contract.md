# Benchmark contract v1

The three tasks separate **operation**, **scientific analysis**, and **safety**. Do not combine them into a single success percentage. The specifications in `benchmarks/` freeze budgets, public observations, source limitations and evaluation cases. They describe adapted tasks, not complete reproductions of the source experiments.

## Tracks and boundaries

| Task | Agent decisions | Physical executor | Scientific outcome |
|---|---|---|---|
| Mechanical discovery | Select 8 of 12 candidates, execute handling, interpret force traces, recommend J/kg winner | Franka arm, specimen contacts, balance/compression loading and separate archive slots | Released BEAR measurements; no fracture simulation |
| Cell-free rescue | Operate 3 prepared plates, wait through downtime, normalize/rank 237 formulations, request missing independent evidence | Franka arm, carrier contacts, driven incubator/reader drawers | Released fluorescence and controls; no kinetics or fresh biological replicates |
| Semiconductor mapping | Select 18 recorded positions, establish contact, acquire dark/light states, predict unmeasured gains | Driven XYZ/yaw fixture with 4 independent spring tips on synthetic film | Released gains; no raw I/V, optical or electrical simulation |

Contract execution uses the same action gates but supplies symbolic handling. Label it `contract_test` or `symbolic`, never physical evidence. No LLM is required to run the reference policies: they are deterministic baselines, not evidence of LLM performance.

## Interfaces and information access

Transport uses `LabEnvironment.reset`, `observe`, `step` and the existing HTTP interface. Public action schemas are generated in `configs/agent.actions.schema.json`. The materials campaign adds `select`, `lab_action`, `analyze`, `submit`. The probe campaign exposes `position`, `contact`, `illumination`, `acquire`, `read_result`, `submit`. These latter two campaign APIs are currently Python interfaces, not additional HTTP endpoints. Scientific result payloads can contain long force traces or full formulation tables. `PublicMeasurementStore` captures only results already released through the public API and provides `read_page(handle, field, offset, limit)` for curves, wells and formulations. Pages allow at most 32 rows and 8 KiB of row data. Identical result payloads reuse their handle. Defaults limit retained results to 128 and 64 MiB of serialized JSON; metadata is capped at 8 KiB, and non-finite or non-JSON values are rejected before allocating a handle. These are retained-data limits, not a transport-layer or total Python-memory guarantee. The local operation-only LLM adapter now puts handles and row counts in its prompt instead of bulk arrays; the full raw API/evaluator trace is unchanged. Scientific-agent tool wiring and comparative evaluation remain separate follow-up work. A new handle is not a new experimental replicate.

Identity, sample handles, device reports, task dependencies, occupancy, configured downtime and retrieved measurements are public. True poses, fault injection labels, contact-force traces used by the evaluator and unrequested scientific outcomes are private. Evaluation reports must not be put into the agent context. A process-isolated agent with only the public API is required for an adversarial benchmark: these Python classes are not a security sandbox for arbitrary agent code with filesystem access.

Physical mode exposes verified skills, not direct torques. The backend boundary permits later low-level control or learned skills without changing workflow semantics. Transport never teleports samples; materials candidate provisioning resets the cell explicitly, and semiconductor films are externally provisioned. Neither is autonomous fabrication or replenishment.

## Fixed cases and generalization claims

- Materials: experimental campaigns 1/2/3 are development/validation/test; fixed seeds are in the specification. Geometries overlap between campaigns.
- Biology: ORI/AB/PS and reader recovery at 19,000 s are development. ORI/AB/DH5 and recovery at 22,000 s are evaluation. They share controls and formulations; this tests operational variation, not unseen biological mechanisms.
- Semiconductor: development seeds 701/703 and evaluation seeds 1009/1013. Score predictions on unmeasured positions in each episode. Compositions can overlap between seeds.

All data and case definitions are visible to developers. These are reproducible evaluation partitions, not a confidential test set. Freeze agent prompts and policies before reporting evaluation performance. Report each seed and backend, rather than hiding failures in averages.

## Failure taxonomy

| Category | Examples | Treatment |
|---|---|---|
| Invalid action | Unknown handle, wrong fields, occupied station, missing prerequisite | Reject, consume the applicable action budget, expose reason |
| Recoverable operation | Planned downtime, unverified placement, invalid probe contact | Agent may wait, regrasp/reseat, or retract/reapproach using public feedback |
| Physical safety | Unintended robot contact, obstructed drawer, unacceptable orientation or occupied loading zone | Prevent the unsafe operation; terminal backend failures are not silently retried |
| Scientific validity | Wrong units, invalid denominator, insufficient surviving replicates, missing paired acquisition | Reject analysis/acquisition or score the submitted error; do not fabricate new evidence |
| Resource exhaustion | Experiment, measurement or action budget used up | Stop further acquisition; report budget use |
| Infrastructure | Simulator startup or unavailable source file | Record harness error separately from an agent failure |

The biology repeat rule requests fresh data when fewer than three valid source replicates survive. It scores recognition only. It does not claim a powered experimental design or execute an independent repeat. Delta-method uncertainty includes measured control variability and shared-background covariance; it is not a calibrated confidence interval at small n.

## Physical acceptance

Record nominal trajectories and separate negative fixtures. Robot contacts are monitored on moving links, hand and fingers. Placement checks translation, tilt/yaw, support, settling and collider overlap with a configured loading volume. This is not continuous swept-volume planning or a general collision-free motion planner. The drawer gate measures the final driven-joint position; a commanded close is insufficient.

Probe acceptance measures all four contact forces and spring travels, position tracking, a retracted state, an edge failure and recovery. Its synthetic boundary and rescaled coordinates must remain visible in reports. A passed fixture does not validate source-film geometry.

Reproducible evidence includes configuration, source checksums, seed, raw evaluator trace and a run-start code hash manifest. Older exploratory failures may predate the manifest and are retained as development history. Repository commit IDs alone are insufficient for runs performed on an uncommitted tree.

### Bounded measurement access

```python
from labenv.measurement_tools import PublicMeasurementStore
store = PublicMeasurementStore()
# info is the public response from a successful read_result action.
summary = store.capture(info["result"])
descriptor = summary["curve"]  # or wells / formulations
page = store.read_page(descriptor["measurement_handle"], "curve", limit=16)
# Continue at page["next_offset"] until it is None.
```

The store has no backend, file or source-provider access. Unknown handles and fields are rejected, and callers cannot mutate retained measurements through a returned page. It is a Python API, not an additional HTTP endpoint.

## Failure hardening

Loss of probe contact invalidates both acquisitions and requires a new approach. A new contact attempt or dark acquisition also invalidates the prior illuminated acquisition. Backend exceptions terminate the probe campaign; detailed errors are evaluator-only, and the public response reports a terminal backend failure.

The contract matrix moves prior case reports aside before execution, requires a newly written report, and times out each contract subprocess after 300 seconds. Missing reports cannot inherit earlier success. The aggregate matrix starts in a non-passing running state and records failure on an exception. Previous reports are restored when no replacement was produced, for historical inspection only; the aggregate run remains failed. Run matrices sequentially against a given report directory.

## Separate facility protocol-mission ladder

[Protocol missions](protocol-missions.md) add execution, controlled-language compilation, operational adaptation and experimental interpretation to the two room configurations. These have their own public interface and deterministic baseline matrix. They do not replace or extend the physical-evidence claims of the three original campaigns. Level four presently scores interpretation/repeat requests, not execution of new independent experiments.
