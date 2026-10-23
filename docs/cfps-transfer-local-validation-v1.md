# Actual local-model validation of the CFPS transfer task

This version connects the [source-backed transfer contract](cfps-hero-workflow-contract-v1.md)
to the pinned local Qwen3-30B CPU service. It tests actual scientific tool
selection on historical observations. It starts no device simulation, new
reaction, fresh preparation or calibrated biochemical predictor.

The fixed design permits eight source acquisitions and fourteen decisions.
The initial conditioning context is AB; target contexts are PS and DH5. Every
one of the 111 shared recipes remains selectable. The 337-entry menu includes
both target controls, every recipe/context acquisition, deterministic analysis,
every recipe recommendation and abstention. Unavailable choices return the
contract's actual refusal. No action is corrected, retried or substituted.
An abstention uses the model's own exact preceding rationale as its reason.

The public projection is a pure function of released contract observations.
It includes all 111 recipe IDs, conditioning normalized outcomes, source
reaction-well counts and composition. Five constant fields are factored once;
the eleven varying fields use dictionaries of their original source strings.
Every original composition can be reconstructed exactly. This encoding reduces
tokens without selecting a top-k subset or consulting target outcomes. Acquired
target rows and controls remain visible, alongside every actual previous choice
and outcome. A requested analysis remains visible with its acquisition revision
and currentness; an analysis creates no new source observation.

An early development encoding exceeded the service's 16384-token context
before any completion was requested. The lossless dictionary version reduced
the final initial tokenizer count to 11517 and a conservative eight-acquisition,
fourteen-event fixture to 14101 before the choice appendix. Both retain at
least 512 tokens of extra allowance in the tokenizer-only characterization at
`reports/cfps-transfer-context-preflight-001/qualification.json`. These are
development tokenizer checks, not agent decisions or scientific outcomes.
The actual runner separately retains the exact native chat template and
`/tokenize` exchange before every rationale and choice completion. It uses
`add_special:true` and `parse_special:true`, matching the pinned completion
implementation, and requires prompt tokens plus requested output to fit the
actual recorded context capacity. It compares that count to the returned
completion's prompt count. Overflow or mismatch stops and preserves the
attempt; no candidate, history or reply is silently trimmed. An actual reply
is retained even if a subsequent prompt-count check fails.

The source snapshot includes every owned application Python file and the
native tokenizer API implementation before the first completion. The source
CSV bytes are pinned independently. The model receives only messages and an
integer-choice schema; neither the private source object nor the full-source
evaluator is supplied as an actor tool. As a public historical dataset, this
still cannot establish freedom from model pretraining contamination.

The independent assessment rebuilds the source partition and manifest, decodes
every actual public prompt, reconstructs every selected tool and exact released
row, enforces both budgets and rejects an early unresolved prefix disguised as
exhaustion. It binds all native attempts, including any unfinished or failed
attempt, before making a whole-run claim. An owned tokenizer-only review
independently redecodes completed output token IDs, and the campaign audit
recomputes that assessment from retained exchanges. Model, revision, model
SHA-256, vocabulary, EOS, process generation and context capacity remain
explicitly linked. This is integrity evidence, not cryptographic proof of model
authorship or scientific correctness.

The in-process assessment withholds terminal-supervisor qualification. The
separate postterminal reviewer observes real supervisor/child process IDs,
start ticks, arguments and working directory while the run is alive, waits for
that exact generation to exit and reconstructs the assessment again. An
unresolved fourteen-decision sequence or abstention can have valid execution
integrity while producing no recommendation. Historical regret remains an
evaluator-only, post-hoc source metric; it never enters the model prompt.

The new entry points are:

```bash
vendor/IsaacLab/.venv/bin/python scripts/run_cfps_transfer_agent_v1.py \
  --output reports/cfps-transfer-agent-local-001 \
  --service reports/local-cpu-quant-agent-002

vendor/IsaacLab/.venv/bin/python scripts/review_cfps_transfer_agent_v1.py \
  --campaign reports/cfps-transfer-agent-local-001 \
  --owner reports/your-exact-recorded-supervisor \
  --output reports/cfps-transfer-agent-review-local-001
```

Use the ordinary owned launcher for the first command and start the second
while that exact supervisor is still live. Fresh directories are required.
The first actual attempt was admitted after software qualification 156 passed
990 tests with no failures, errors or skips. Owner 104 supervisor 2726926/start
19151703 controls child 2726928/start19151706. Reviewer 105 supervisor 2726968/
start 19151733 controls child 2726970/start19151736 and genuinely observed the
first pair's live generation before waiting for its exit. Both captured 530
source files. The output is `reports/cfps-transfer-agent-001`, with independent
review at `reports/cfps-transfer-agent-review-001`. At admission the first actual
rationale request was in flight; no terminal scientific or whole-run result is
implied. Inspect those outputs for the eventual outcome. Fourteen CPU tests
cover the source contract and actor adapter, including hidden-target exclusion,
exact composition decoding, all 337 choices, budget/caching behavior, native
context refusal and wrong-deployment/vocabulary/EOS mutation rejection.
