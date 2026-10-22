# Live scientific agents in native laboratories

The public loop exposes only a world's released sensor events and accepted
command history. One action can be outstanding at a time; observation revisions
reject stale or duplicate delivery. Transport uses the qualified odometry/IK
skills. The commands below use the legacy protocol-1 launcher. For per-world
refusal, truncation, repeated physical resets and terminal rewards, use the newer
[protocol-2 session guide](native-scientific-sessions.md). Fatal physical faults
can still stop a shared worker; general fault isolation remains open.

## Accepted evidence

- [Actual local 14B native sessions](../reports/native-session-local-agents-002/session-audit.json):
  both full mobile workflows completed; one conclusion was valid, the other
  accepted 2.948 g for the authored 8 g specimen. All 53 execution/provenance
  checks passed. Nine real local calls; separate contexts, serialized inference,
  reference robot motion, and no substituted scientific recovery.

- [Four complete public-feedback labs](../reports/native-live-control-workflow-001/control-audit.json):
  53 checks passed. The clear case skipped withdrawal; three support cases
  physically withdrew support, reweighed, assayed and archived. Reference policies.
- [Model revision and separate execution](../reports/native-rehearsal-005/transfer-audit.json):
  52 checks passed, four valid final mobile workflows. The model explanation was
  inconsistent with its corrective commands. The initial protocol was supplied.
- [Native Cosmos input/operation audit](../reports/native-live-visual-fixtures-003/control-audit.json):
  actual image inputs verified, one valid and one invalid conclusion. No useful
  visual recovery is claimed. Earlier failed attempts remain separate artifacts.
- The live 4B text actor repeated operations until its budget was exhausted.
  Unfinished runs are unscored, rather than counted as invalid accepted results.

## Run a fresh workflow

Run from repository root with a fresh output directory. Each launcher owns the
shared kernel GPU lease; do not bypass it. No presentation video is generated.

```bash
python3 scripts/run_native_controlled.py --controller reference --num-envs 4 \
  --stage workflow --cameras \
  --physical-cases configs/experiments/native-heldout-fixtures.json \
  --output reports/native-live-control-my-run

# Local cached text model; independent contexts, explicit two-call decisions.
python3 scripts/run_native_controlled.py --controller model --num-envs 4 \
  --stage workflow --cameras \
  --physical-cases configs/experiments/native-heldout-fixtures.json \
  --output reports/native-live-model-my-run

# Actual Cosmos, three frozen camera views per observation, seeded sampling.
# This paired fixture has runtime evidence; successful full visual recovery is open.
python3 scripts/run_native_controlled.py --controller cosmos --num-envs 2 \
  --stage balance --cameras \
  --physical-cases configs/experiments/native-visual-pair.json \
  --output reports/native-live-visual-my-run

python3 scripts/audit_native_controlled.py reports/native-live-control-my-run
```

The finite menu contains every scientific operation, including unsafe ordering
and an out-of-domain force. Numbering rotates independently of measurements.
There is no scientific recovery mask or fallback policy. A public explanation
costs a separate text-model call. Cosmos instead uses explicitly capped reasoning
followed by the disclosed choice grammar. These configurations are not a matched
performance comparison.

Cosmos requests place native media before task text and use the reasoning/sampling
settings described in `vendor/cosmos/cookbooks/cosmos3/reasoner/reasoner_prompt_guide.md`.
The actual service source, decoding settings and per-request seeds are preserved.
Camera snapshots share a physics step and observation revision; old revisions
cannot be requested after a new action. The independent auditor checks PNG bytes
against both the native renderer record and actual model-service input hashes.

## Use an explicitly configured external text model

This is an optional interface retained for reuse. Current hackathon validation
uses local cached models only; external access is not a dependency.

An OpenAI-compatible text endpoint can replace the local model without changing
the physical workflow or observation interface. Configure its key in
`AUTOLAB_AGENT_API_KEY`; never include a key in an endpoint URL or command file.

```bash
python3 scripts/run_native_controlled.py --controller model --num-envs 4 \
  --model-endpoint https://YOUR-ENDPOINT/v1 --model YOUR-MODEL \
  --model-revision YOUR-DECLARED-VERSION --stage workflow --cameras \
  --physical-cases configs/experiments/native-heldout-fixtures.json \
  --output reports/native-live-model-external-my-run
```

No external provider is contacted by default. The client records requests,
returned model identifiers, token usage and actual choices. External checkpoint
identity is operator declared and explicitly unverified; it is not presented as
a locally inspected model. Provider-specific compatibility and a physical run
must be validated before using a new endpoint in an evaluation.

## View evidence

```bash
python3 scripts/serve_research.py --port 8788 --operator
```

Open `http://127.0.0.1:8788/?view=nativeLabs`, select the run's `physical` scene,
and inspect each world's actual decisions, public explanations, sensor lineage
and camera inputs. Model choice and device execution are distinct events.
The recorded-position scrubber never reconstructs unrecorded camera pixels.
The observer/evaluator routes are for humans and are excluded from agent inputs.

Existing browser launch/stop presets cover reference, static-plan and the fixed-cell
model-selected materials campaign.
Live-controller workflows currently use the CLI above; adding them to the
persistent operator supervisor remains frontend work.

## Image description before scientific action

An optional Cosmos profile first generates a short, separately costed description
from only its current three images. That call receives no sensor readings,
previous actions, command menu or evaluator labels. Its public description then
joins the normal images/readings in a second model call choosing the actual
operation. All eight actions remain available; no diagnostic sequence is inserted.

```bash
python3 scripts/run_native_controlled.py --controller cosmos --visual-description \
  --num-envs 2 --stage balance --cameras \
  --physical-cases configs/experiments/native-visual-pair.json \
  --output reports/native-live-visual-description-my-run
```

The service records free-form description calls separately from constrained
action calls, including actual image hashes, decoding seeds and token cost.
`native-live-visual-fixtures-004` failed physical qualification: the model selected
acceptance without current measurements and its spatial description was incorrect.
It is not a passed visual-recovery result. A new prompt profile is a development change,
not evidence of improvement over an earlier profile.

Live balance acquisition now reports an unsuccessful stability window to the
requesting controller without choosing a recovery command or weakening acceptance
thresholds. A new weighing request clears the previous current mass. Other
operational precondition errors can still terminate a worker; general multi-agent
failure isolation is not qualified. The eight-world reference profile passed
complete physical workflows and a 97-check independent audit, including a real
refused acquisition followed by explicit diagnosis, withdrawal and fresh weighing.
The public action description states that replacement rule, and independent
scoring rejects reuse of an older mass after a newer refused acquisition.
