# Editable drafts and frozen rehearsal records

Optional presentation `evidence-ledger-4` adds model-selected editing to procedure
authorship. It addresses two interface limitations exposed by the retained
version-3 failure: an appended prefix could not be edited, and repeated inspection
of a failed rehearsal record could be confused with waiting for new execution.
These are development hypotheses; no causal explanation or improvement is claimed.

The model may select:

- `undo_last_draft_command`: remove exactly the last command of its own unexecuted
  draft. The previous executed plan and physical observations remain unchanged.
- `clear_draft`: empty its own unexecuted draft. An empty edit returns `no_effect`.
- Every existing command, public draft check and available rehearsal-world read.
  Premature acceptance, wrong-port transfers and unsupported strain remain
  selectable. No diagnosis, replacement command or acceptance is inserted.

Each edit or inspection consumes one of the unchanged **32 authoring decisions**.
The draft still has **20 command slots**. At capacity, appending is explicitly
refused without changing the prefix; the model can choose an edit. This does not
refund decisions or provide another physical rehearsal credit. Terminal acceptance
still finishes authorship immediately, without certifying the experiment.

## Public evidence semantics

Every requested edit/append records its exact before/after command lists. The
last requested draft-inspection report stays unchanged after editing; a separate
bookkeeping flag states whether its inspected commands match the current draft.
It is not automatically rerun or converted into a scientific-validity verdict.

Rehearsal-world reads include SHA256 of the canonical UTF-8, sorted-key, compact
JSON world record, its per-world request count and whether that canonical record
matches an earlier read. This fingerprint is separate from the source file hash. The interface explicitly
states that these are frozen post-execution records: reading them does not run,
resume or wait for an experiment. `completed=false` means the recorded workflow
operations did not complete; it does not mean a read is waiting for live work.
Unrequested worlds' observations and evaluator results are not supplied.

The independent authorship assessment reconstructs edits, capacity refusals and
read receipts without calling the production edit/append/receipt functions.
It checks subsequent complete model requests and the final exact procedure.
Historical version-3 wire prompts still pass their compatibility assessment.

## Qualify before another physical campaign

The optional `--revision-from` probe input must be a cleanly stopped, terminal
physical phase with passed independent execution integrity. Invalid or unscored
experiments are eligible evidence. The loader binds the original plan, every
audited input, frozen room configuration and exact public observation projection.
Unfinished workers and substituted observations are rejected before model loading.

Inference-only revision probe `reports/room-decision-workspace-004` completed
using the actual four-room failed development phase from campaign 002 and the
cached local 14B checkpoint. Independent assessment 005 passed **249 checks over
20 actual calls**. The model requested no rehearsal-world read or draft edit and
authored `weigh → inspect_support → spatial_compression(0.08) → accept_result`.
That omits transfer and diagnostic fresh weighing. It is not useful revision or
successful recovery. Interrupted predecessor 003 is retained separately.

From the repository root, with fresh outputs after current frozen-source jobs:

```bash
vendor/IsaacLab/.venv/bin/python scripts/probe_room_decision_workspace.py \
  --checkpoint 14b --public-presentation evidence-ledger-4 \
  --revision-from reports/native-room-plan-campaign-tools-002/development-rehearsal \
  --output reports/my-revision-probe
vendor/IsaacLab/.venv/bin/python scripts/audit_room_decision_workspace.py \
  --probe reports/my-revision-probe --output reports/my-revision-assessment
```

Both the full physical campaign and inference probe capture the new helper sources.
Source/input bytes are checked after the GPU wait and during execution. A successful
offline revision still needs unchanged-command physical execution on separate
frozen cases. Useful recovery, empirical fidelity and rehearsal benefit remain
separate requirements. The earlier interface versions and default are preserved.

## Physical continuation

`scripts/execute_room_probe.py` can bind a finished probe's actual authored plan
to separate frozen physical evaluation cases. It recomputes the independent
workspace assessment, requires terminal clean model ownership and exact original
wire/input records, then freezes the unmodified plan, qualified room bundle and
evaluation cases. It checks disjoint development/evaluation case identities for
revision probes and rechecks all captured inputs after waiting for the GPU.
The existing native delivery/scientific auditor assesses the resulting execution.
Failed authorship, substituted evidence or changed commands never receive a
fallback plan. Reference motion remains in use; no inference occurs in this stage.

```bash
vendor/IsaacLab/.venv/bin/python scripts/execute_room_probe.py \
  --probe reports/room-decision-workspace-004 \
  --bundle reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/worlds.json \
  --require-episode-qualification reports/native-room-episodes-001 \
  --output reports/my-unchanged-probe-transfer
```

Actual transfer `native-room-probe-transfer-001` completed under exact owner 021,
after paired contact diagnostic owner 020 exited. It passed **165 physical
delivery checks over 26,640 shared steps**, with **zero valid and four unscored
experiments**. Required compression results were missing and acceptance was
refused. Read-only review `room-probe-transfer-review-001` independently recomputed
249 authorship and 165 physical checks, then passed 11 cross-stage identity checks.
Both owned transfer/native workers exited. This validates the handoff while
retaining the unsuccessful scientific procedure. Three tests use actual completed and
interrupted inference records and changed/missing/escaping inputs. The viewer's
ownership check also requires the exact `execution` phase, coordinator output,
native child, session UUID and OS parent. Software qualification 110 passed
561 tests with unchanged sources. This continuation is developmental validation,
not a new agent-selected rehearsal campaign or a matched benefit estimate.
