# Observation-dependent experimental programs

Updated 23 October 2026. **Implemented; actual local-model authorship verified.
Complete-room physical qualification is queued, not passed.**

An experiment can now be a bounded graph of device commands, public-observation
branches and explicit stops. Each furnished laboratory executes its own graph
state against its own observations. A shared program does not mean independently
reasoning scientific agents or a learned robot policy.

This moves beyond a fixed command list without supplying a recovery policy. A
program can inspect a measurement, choose an intervention, repeat an operation or
stop. The model chooses the commands, branches, thresholds and budgets. No action
is inserted, repaired or retried by the interpreter. The normal reference motion
skills still execute the requested robot movements.

## What actually ran

The cached local Qwen3-4B-Instruct checkpoint
`cdbee75f17c01a7cc42f958dc650907174af0554` ran offline on the CPU with FP32
weights. Readbacks verified CPU tensors, hidden/uninitialized CUDA, exact
checkpoint digests and the owned process generations. This is a distinct deployment
from the earlier GPU NF4 14B agent and from the retained CPU BF16 attempt.

| Attempt | Actual outcome | Independent review |
| --- | --- | --- |
| Author 003, workspace 1 | Eight selections repeatedly reopened the same archived record; the budget expired without a program | 83 checks; 16 actual calls |
| Author 004, workspace 2 | Submitted an invalid program: list of nodes, integer references and quoted JSON commands | 42 checks; three actual calls |
| Author 005, workspace 3 | Authored a valid ten-node graph with two observation branches | 44 checks; three actual calls |

The workspace-3 change adds a task-neutral JSON schema and explicit structural
types. It supplies no command ordering, diagnostic threshold or scientific repair.
The executor still rejects invalid programs unchanged. Earlier failures are retained.

Author 005 used **10,926 input tokens, 553 output tokens and 302.91 seconds** of
recorded CPU inference. It chose to submit without inspecting any archived
records. Its graph checks mass/assay freshness and includes bounded retry paths.
It **omits support withdrawal** and starts with a same-port transfer request. These
choices remain unchanged in the physical submission. A valid program is not proof
of a valid scientific conclusion; operational freshness can accompany a biased mass.

These are authoring runs, **not fresh physical rehearsals**. The available records
come from the earlier completed four-room experiment, whose evaluation split stays
preserved and is explicitly reused as developmental evidence. True masses,
support configuration, scientific scores and the new evaluation cases are excluded
from the model's authoring context.

Reviews copy only the completed requests belonging to each actor, while the CPU
server may remain available. They reconstruct exact prompts, choices, replies,
token usage, requested archival reads, reserved-case lineage and source hashes.
Process identity is a point-in-time observation, not a claim of perpetual liveness.
The parent physical evidence remains bound to the repository's existing reports;
the small review directory alone is not a portable copy of all parent artifacts.

## Program and transport contract

- `nodes` is an object of named nodes. Commands and conditions are nested JSON
  objects; references are string node IDs.
- At most 32 nodes, 64 graph steps and 20 attempted device commands. Loops are
  allowed within those explicit budgets.
- Public fields have explicit types and units. Missing or stale comparisons
  refuse execution; they do not become numeric zero. `available` can test for
  usable observations without inventing a measurement.
- Support/mass readings bind to the current support revision. Freshness describes
  operational state and does not certify measurement accuracy.
- A program stop, unavailable condition or exhausted interpreter budget aborts
  only that world, unscored. The adapter records the detailed program cause and
  sends the native API's supported `policy_error` reason, then records the actual
  response, terminal observation/evaluation and acknowledgement.
- Terminal evaluation stays separate from the public sensor envelope. Branches
  cannot query a true mass, reward, sibling world or scientific score.

The first queued engineering reference was intentionally stopped **before native
execution** when this abort-protocol incompatibility was found. Its frozen sources,
intervention reason and interrupted owner exit remain in reference attempt 001 / owner
036. Actual loopback tests now exercise the adapter against the native HTTP API,
including own-world isolation and acknowledgement. They are transport tests, not
new physics qualification.

## Full-room validation queue

| Submission | Role | Configuration |
| --- | --- | --- |
| `native-room-reference-program-002`, owner 037 | Engineering reference; never substituted for the model | Four declared development cases |
| `native-room-model-program-001`, owner 038 | Exact model-authored program 005 | Four separate cases reserved before inference |

Both use four furnished rooms, the compact/distributed layouts, actual mobile
handling and the bounded native 3D elastic/contact instrument with cameras.
Independent physical assessment binds contact custody, mass acquisition, loaded
jobs, independently recomputed energy, scene assignment and terminal outcomes.
Independent causal replay then reconstructs every branch from its exact public
reading and accounts for every delivered command and native abort. Explicit
unscored failures remain distinct from invalid scientific conclusions.

Owner 037 waits for existing GPU diagnostic owner 035. Owner 038 waits for 037.
The longer existing MPM and biology jobs keep their original inputs and ownership.
Do not treat a saved waiting/running flag as current process evidence, and do not
edit any source/input captured by a queued or running submission.

To inspect the authored graph and its review:

```bash
cat reports/scientific-program-author-005/program.json
cat reports/scientific-program-author-review-005/audit.json
cat reports/native-room-model-program-001/run.json
```

To independently reassess a completed program execution:

```bash
vendor/IsaacLab/.venv/bin/python - <<'PY'
import json
from labenv.scientific_program_physical_audit import audit_run
print(json.dumps(audit_run('reports/native-room-model-program-001/execution'), indent=2))
PY
```

This requires actual completed artifacts. It does not launch or restart physics.
The execution driver also writes `execution/program-audit.json` automatically.

Full software qualification **142 passed 720 tests**, with unchanged sources and
no failures, errors or skips. The maintained readiness report separately records
authorship as passed and both new native program gates as pending. Its overall
57 passed / 39 not passed / four pending counts are bounded acceptance checks,
not completion percentages.

## Open scientific goals

Physical transfer, useful model-selected diagnosis, new physical rehearsal,
protecting the conclusion, independent useful scientific actors and comparative
rehearsal benefit remain separate requirements. No physical result is inferred
from compilation, these provenance checks or waiting in the queue. Further biology
fields/providers require explicit public observation contracts; this first program
interface currently targets the mobile materials workflow. All ten hackathon
workstreams and the larger stretch goals remain active.
