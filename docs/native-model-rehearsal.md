# Native local-model scientific rehearsal

The scientific agent can now use the actual CPU-native quantized model service
without occupying the physics GPU. This is a versioned extension of the earlier
FP32 CPU actor, not a replacement of the model inside an existing experiment.

## Pinned deployment

The running model is the official
[`Qwen/Qwen3-30B-A3B-GGUF`](https://huggingface.co/Qwen/Qwen3-30B-A3B-GGUF)
revision `e4d4bafdfb96a411a163846265362aceb0b9c63a`, file
`Qwen3-30B-A3B-Q4_K_M.gguf`,18,556,685,824 bytes, SHA-256
`0d003f6662faee786ed5da3e31b29c978de5ae5d275c8794c606a7f3c01aa8f5`.
It runs as `qwen3-30b-a3b-cpu-q4km-native` on loopback 8800 with eight CPU
threads, 16,384-token context and GPU layers disabled. Model preparation,
runtime sources, compiled library/model identities, process generations and the
listening socket have separate captured receipts. Weights are not committed.

`labenv/quantized_cpu_inference.py` records each actual native template request,
completion request, response, model identity, token counts and before/after
process proofs. Numbered choices retain exact constrained output; free-form
program proposals are not repaired or replaced. No cloud endpoint, automatic
fallback, fake reply or model swap is used.

## Actual campaign

`reports/native-quantized-program-campaign-001` / owner044 froze sources,
predecessor authorship and new v3 case reservations before inference. Its first
actual decision selected `rehearse_program` under `broad_alignment`. The stated
rationale named a different profile; that mismatch is preserved rather than
rewritten as correct reasoning.

The first fresh four-room physical rehearsal completed 95,016 shared steps with
two valid and two invalid conclusions. The actor requested a second rehearsal.
These are developmental observations; no useful revision, final transfer or
rehearsal benefit is claimed while the campaign remains unfinished.

The unchanged tool controller supports replacement graphs, budgeted fresh
physical rehearsals, exact per-world public-record reads, reopening older
rehearsals and explicit finalization. Rehearsal scores, true specimen mass,
realized configuration and final evaluation cases are excluded from planning.
Physical phases must independently pass integrity assessment before the public
projection becomes available to the model.

`labenv/native_program_campaign_audit.py` reconstructs the complete causal agent
trajectory using the exact recorded replies and independently rebuilt public
records, without running a new model or simulator. It binds pre-inference cases,
predecessor authorship, sources, actual owned terminal exit, each physical phase
and final transfer. A provenance failure clears subordinate qualification flags.
Assessor049 waits for the exact owner generation to exit. Earlier assessor045
was deliberately retired before a stricter fresh assessment; its interruption is
preserved.

The completed earlier 4B campaign made two fresh physical rehearsals but exhausted
its decision budget without finalization. It supplies a concrete failure case,
not evidence that access to simulation improved scientific decisions.

## Inspect it

```bash
python scripts/autolab.py status
python scripts/autolab.py status --json
```

Open
[the native control room](http://127.0.0.1:8801/?run=native-quantized-program-campaign-001&phase=rehearsal-000&world=0).
Select a world, a program node, a recorded pose or **Inside material**. Native
mesh/camera snapshots, robot poses, journal events and model calls have distinct
clocks. The observer is read-only and starts no physics or inference. A raw native
request/reply link is not labeled an independent scientific assessment.

Use the [runbook](expansion-runbook.md) for exact owned launches. New scientific
attempts require fresh output directories and pre-inference case reservations;
do not rerun an already revealed evaluation as if it were held out. Do not edit
captured source bytes while any actor, assessor or service that guards them is live.
