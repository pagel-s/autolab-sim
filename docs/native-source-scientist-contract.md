# Native source-domain scientific decisions

`labenv/scientific_skill_actor_v2.py` separates the reusable decision mechanism
from a scientific domain. `ScientificSkillActor` receives an explicit contract,
skill menu and public-observation validator. `source_actor` freezes those inputs
to `source_contract()` and `source_skill_menu()` for this qualification. Changing
the old elastic actor's task text is not part of this path.

The source objective is author-reported absorbed energy in J divided by a
physically acquired balance reading in kg. Historical BEAR results are released
only after the source instrument completes its physical loading/interlock
sequence. The robot handles a rigid envelope. This does not simulate the
published specimen's deformation, produce new compression data, or inherit a
failed elastic solver qualification.

All ten choices remain available: idle, start delivery, weigh, inspect support,
withdraw support, transfer to balance, transfer to compression, retrieve the
published compression result, accept and archive, or stop unresolved. No start,
diagnosis, correction or final acceptance is inserted by the policy. Every
choice, including idle or refusal, uses one of 14 decisions. The actual native
model request and reply are bounded to 64 output tokens. There is no model retry
or forced final action after exhaustion or error.

The public validator rejects unknown fields rather than dropping them. It
permits the acquired balance and support readings, their currentness/custody
context, acquired energy, and the exact acquired curve's relative CSV path and
hash. It excludes body/source mass, source parameters, private source-result
paths, evaluator validity, rewards and unacquired results. A current reading is
not certified accurate. Source jobs must belong to world0 and the current epoch;
public action receipts cannot cross epochs.

`NativeSourceScientistPolicy` in
`integrations/arena/native_source_scientist_policy_v1.py` uses the actual local
`NativeCPUModel` and requires `InteractiveSourceWorkflow`. Its imported
configuration must be called with `interactive=True`, the recorded-source
instrument factory and recorded-source measurement domain. It owns exactly one
native world.

Physics is held while a model call runs at a released boundary. The actor records
the exact observation, event count, epoch and physics step before and after the
call. Any change discards the reply. A delivery requires exactly one subsequent
native control step and the source action term's retained apply-time buffer
record, including raw/processed values and scientific-request indices. This
allows a terminal stop to be acknowledged after native auto-reset has zeroed
the current buffers. A reset cannot silently discard an outstanding request.
Wall inference time and simulated time remain separate.

The software preflight is
`reports/native-source-scientist-preflight-002/qualification.json`: 16 tests pass
in each CPU and Arena Python runtime, with stubbed model replies and SDK
constructors. It covers all choices, leakage and stale/cross-world substitutions,
budget exhaustion, no-step/extra-step delivery, duplicate requests and reset
delivery. It does **not** qualify a model deployment, native source workflow,
scientific success, or a rehearsal benefit. Those require new actual runs and
independent assessment.

## Owned native driver

The new entrypoint is
`integrations/arena/qualify_native_source_scientist_v1.py`. It provisions one
explicitly selected source specimen and its matching factory/domain. The original
declaration and one-row subset are retained separately. A different specimen,
mass or source parameter cannot borrow the reference's qualification.

`labenv/native_source_prerequisite_v1.py` freshly rederives the completed reference
assessment with its actual outer-owner proof. It retains all raw report files the
assessor reads, including source jobs and trajectories, and hashes the external
archive/source inputs. A passed summary alone is insufficient. The driver refuses
admission until the native source reference is actually qualified; current124 is
still queued, so no model run is admitted or implied here.

The driver calls the existing interactive policy without supplying a scientific
sequence. Its compatibility-only compiled plan contains an acceptance placeholder,
but the interactive controller clears that queue. It starts neither delivery nor
acceptance until the actual model requests it. Rewards are empty. Each successful
acknowledgment additionally records the actual post-step SDK counter and
decimation, so independent assessment can check execution rather than infer it
from the requested command. Errors, budget exhaustion and unresolved prefixes
remain visible instead of receiving a fabricated successful ending.

Driver preflight002 passes seven CPU-only tests in each installed runtime using
the actual published specimen declarations. These check source selection,
reference membership and observation-only acknowledgment instrumentation. They
start no native room or model. The complete native/model run, all-token review
and independent episode assessment remain separate acceptance gates.
