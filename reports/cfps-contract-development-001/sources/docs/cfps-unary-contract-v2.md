# Unary CFPS commands: separate a chosen action from the execution receipt

Development milestone after actual run133, not a new actor result. That run
made one actual call, acquired no target data and abstained. Its explanation
incorrectly treated the fixed interface-authored reason as an instruction. The
literal displayed command may have contributed, but this is not a demonstrated
causal explanation or evidence that the new interface improves decisions.

`CFPSActionCodecV2` exposes the same337 choices through complete domain commands,
with `{"action":"abstain"}` as a unary operation. Reason fields are rejected for
this external command. Encoding it still produces Gym336, whose **unchanged
actual execution receipt** contains the fixed authored reason. The model's
explanation is a third, separate record. No receipt is rewritten and no reason
is silently attributed to the model.

The explicit contract registry in `labenv/cfps_actor_contract_v1.py` selects
`cfps-unary-abstention-command-2` or the original
`cfps-explicit-reason-command-1`. It never infers a version from outcomes and
refuses unknown contracts. The unary projection removes the literal abstention
example/reason metadata from the command interface and describes its actual
parameter-free syntax. It retains all111 complete recipe identities,
compositions, controls, acquired observations, currentness, historical actions,
budgets and costs. The system instruction introduces no preference for controls,
acquisition, recommendation, abstention or a recovery plan.

Six CPU tests pass under the qualified isolated interpreter. They round-trip
all337 commands, actually execute every unchanged Gym action, cover all six
context orders and distinguish selected command, actual receipt and explanation.
They also check unchanged reward/refusal/cache/truncation behavior, complete
recipe/data projection, no mutation of the input observation and rejection of
old reason fields/extras/invalid types. The initial development test found a
shared projection dictionary alias; the new projection now copies defensively.
No source observations, old run records or admitted modules changed.

## Explicit execution and independent assessment

The NEW `scripts/run_cfps_contract_agent_v1.py` requires `--actor-contract` and
records `cfps-contract-agent-design-1`. It selects the codec, projection and
messages through the fixed registry. It reuses the frozen generic
`StructuredCPUModel`, schema builder, parser, context-capacity preflight and
full-byte token validator. No command is filtered on acquired outcomes. A
bounded malformed reply, overflow, truncation, interruption or uncompleted
run remains a failure; no retry or fallback chooses a scientific action.

`labenv/cfps_contract_audit_v1.py` independently replays the selected external
command to the unchanged integer Gym action. It independently reconstructs the
original execution receipt and source-acquisition arithmetic. It binds exact
public partition, contract/projection/schema, model explanation, selected
command, actual native requests/replies, all attempts, tokenizer exchanges,
full decoded bytes, source manifest and all captured source/input files.
Changing the design ID and its hash cannot promote old-contract records.
Coordinated removal of a critical transitive source from both manifest and
frozen tree is rejected. `scripts/review_cfps_contract_agent_v1.py` performs this
read-only assessment; it does not qualify terminal process ownership alone.

`labenv/cfps_contract_terminal_v1.py` and
`scripts/review_cfps_contract_terminal_v1.py` add a distinct canonical runner and
reviewer command containing the explicit contract ID. They reuse the admitted
mixed-runtime profile: the isolated qualified GCC interpreter is used for the
actor, supervisor and reviewer; the actual unchanged token worker still uses
the installed interpreter. Its stability is not newly qualified. The wrapper
checks actual preterminal PID/start-tick/PPID/argv/cwd/runtime/environment
observations against clean terminal owner receipts, exact source currentness,
actual token-worker closure and fresh core replay. It masks integrity flags on
failed ownership. It does not rewrite argv or receipts to satisfy either old
canonical outer path. Review waits, if requested, target the exact owner.

The runner's complete CLI includes `--output`, `--service`, `--actor-contract`,
`--conditioning`, the two ordered `--targets`, `--acquisition-budget`,
`--decision-budget`, `--acquisition-cost`, `--decision-cost` and
`--output-tokens`. Defaults remain14 decisions,8 acquisitions and512 output
tokens. Actual launch must use the declared runtime profile environment and the
new `campaign_command` / `review_command` helpers; no launch is implied here.
The strict review requires `--campaign`, `--owner-record`, `--output`,
`--runtime-profile`, `--actor-contract` and optionally the exact
`--after-owner-record`.

Eighteen focused CPU tests pass:6 codec/projection,8 independent replay/wire and
4 strict-owner tests. All wire/process fixtures in these tests are explicitly
synthetic; no mock is an actual model result. The new execution path is roughly
800 lines of orchestration/assessment plus420 lines of focused tests, because
old immutable audit and canonical owner paths cannot safely be patched or
retrofitted. Core native inference, token decoding, source parsing, Gym transitions
and scientific calculations remain reused rather than reimplemented.

No actual run under the new contract, follow-up acquisition, scientific
recommendation, reasoning improvement or causal harness benefit is established
by this development. The completed133/134 artifacts remain the authoritative
old-contract outcome. A separate independent review, complete software gate and
fresh authorized admission are required before further model validation.
