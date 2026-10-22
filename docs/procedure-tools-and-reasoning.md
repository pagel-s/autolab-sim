# Public device contracts, complete proposals and local reasoning

Updated 22 October 2026. These are optional development interfaces. They preserve
unsafe choices and record unsuccessful models; they do not establish useful
scientific recovery or comparative rehearsal benefit.

## Device and procedure interfaces

`evidence-ledger-5` adds explicit initial/revision stage information and structured
operation contracts. Contracts identify the balance/compression ports, allowed
direct routes, observation freshness effects and device interlocks. They come
from public capabilities, without CAD mass, placement cases or evaluator scores.
They describe individual operations, not a recommended recovery sequence.
Public syntax and all previously selectable commands remain available.

`evidence-ledger-6` also offers `propose_complete_plan`. After selecting it, the
model provides its whole procedure in one JSON response. That replaces its own
unexecuted draft exactly. The syntax compiler checks the container and command
budget; it does not repair wrong stations, missing observations or unsafe science.
Malformed JSON remains a failed call with no retry or replacement. Step-by-step
append/edit tools remain available. The final procedure starts from initial
delivery in a fresh room; previous experiment commands do not run automatically.

Each tool selection still consumes one of 32 authoring decisions. Procedures
still have at most 20 native commands and one optional physical rehearsal.
Whole proposals introduce an additional recorded inference call; costs must not
be compared as if the older interface used the same inference budget.

## Explicit reasoning deployment

`--thinking` uses the same cached local checkpoint with reasoning enabled and a
512-token thought cap. The service limits each actual call further to at most
half its requested output cap. The authoring budgets are explicit:

| Authoring call | Standard | Reasoned |
| --- | ---: | ---: |
| Public explanation | 192 | 1024 |
| Numbered tool selection | 64 | 1024 |
| Complete procedure JSON | 1024 | 2048 |

The independent audit checks declared budgets against actual HTTP requests and
the model runtime. Public explanations remain separate from selected operations.
The six fixed historical actor probes retain their original 192/64 request caps;
they are developmental inference checks, not new physical trajectories.

## Reserved physical cases

`--reserve-evaluation-cases` freezes cases before model loading and binds both
source and frozen bytes during the GPU wait and inference. Cases never enter the
author or actor prompts. A later `execute_room_probe.py` launch must supply those
same cases; a mismatch is refused before creating a physical output or taking
the GPU. The new four-case file is
`configs/experiments/room-probe-v5-evaluation.json`. It is separate from the
original development rehearsal's identities and placements.

```bash
vendor/IsaacLab/.venv/bin/python scripts/probe_room_decision_workspace.py \
  --checkpoint 14b --thinking --public-presentation evidence-ledger-6 \
  --revision-from reports/native-room-plan-campaign-tools-002/development-rehearsal \
  --reserve-evaluation-cases configs/experiments/room-probe-v5-evaluation.json \
  --output reports/my-reasoned-probe
vendor/IsaacLab/.venv/bin/python scripts/audit_room_decision_workspace.py \
  --probe reports/my-reasoned-probe --output reports/my-probe-audit
vendor/IsaacLab/.venv/bin/python scripts/execute_room_probe.py \
  --probe reports/my-reasoned-probe \
  --bundle reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/worlds.json \
  --evaluation-cases configs/experiments/room-probe-v5-evaluation.json \
  --output reports/my-probe-physical
```

An authorship/audit failure stops this chain. No completed plan or successful
experiment is inserted. A completed execution still needs its independent
physical/scientific assessment.

## Actual developmental evidence

- **V5, local 14B, probe 005:** 30 frozen-world reads and two transfer commands,
  then authoring-budget exhaustion. All 76 actual calls and costs are retained.
  Independent authorship audit 006 failed; separate wire/source review verifies
  execution of the failed attempt without qualifying a procedure.
- **V6, local 4B, probe 006:** the model selected a complete proposal and produced
  a 20-command procedure. Current-source assessment 008 passed 427 provenance
  checks over 77 calls. The procedure contains operational conflicts and has
  not been physically qualified; authenticity is not scientific success.
- **V6, local 14B reasoning, probe 007:** completed with seven commands;
  independent audit 009 passed 369 provenance checks over 56 actual calls.
  Its exact unchanged physical continuation 002 failed during frozen-room
  validation before simulation. The traceback and exact-owner absence are
  retained in `reports/room-probe-startup-failure-002`. Scientific validity
  and useful revision were not qualified by that startup attempt. Fresh
  continuation 003 completed all four furnished-room workflows: two valid and
  two invalid conclusions, over 144,984 shared physics steps. Independent review
  confirmed 261 physical and 13 cross-stage checks. It preserved the refused
  weighing attempt and omitted support withdrawal; useful scientific protection
  and rehearsal benefit remain open.

Software qualification 118 passed 579 tests, zero failures/errors/skips, with
unchanged sources, launched under declared CPU affinity 16–31. Suites 116/117
retain SIGSEGV failures. Their cause is not established. Earlier formats retain compatibility checks against original
recorded requests. New source versions need fresh inference/physical evidence.

The software qualifier now uses an owned worker, persists its source snapshot
before tests, captures fatal stderr and records actual return codes/signals.
Three actual subprocess tests include a deliberate child-only segmentation fault.
The unsupervised suite 112 crash and its partial log remain retained. Its failing
module passed five tests in isolation, which does not explain or fix that crash.
Supervised suites 113–115 subsequently passed under their captured source versions.


## Supervise startup as well as the simulator

`scripts/run_owned_command.py --output <fresh-owner-directory> -- <explicit-command>`
retains `owner.json` and `stdout-stderr.log` even if the command fails before
creating its own report. It forwards interrupts and reaps its owned child;
process exit 0 alone does not qualify any experiment. The physical-probe launcher
also watches this supervisor's lifetime. Native children retain their existing
GPU leases and parent-death cleanup.

Continuation 002 failed before physics and is preserved. Continuation 003 uses
this supervisor and the same model-authored procedure and reserved evaluation
cases. Its runtime CPU-affinity diagnostic changes no device commands, scientific
limits or evaluation cases. Inspect its final physical audit before making any
scientific claim.
