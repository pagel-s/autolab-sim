# Independent native token/text assessment

The native transport recorder preserves actual generated token IDs, native
responses, public prompts and per-call process identities. Its original wire
assessment checked request/response linkage and token accounting but did not
independently decode the IDs. A review demonstrated that arbitrary replacement
IDs could pass that narrower check if their types and counts remained valid.
The frozen recorder and all original calls remain unchanged.

The separate new assessor uses the actual pinned local 30B service's tokenizer,
with exact before/after process identity checks on every request. It reads the
vocabulary size and EOS metadata, then detokenizes the original recorded IDs.
Out-of-vocabulary IDs are rejected locally before any native request. The decoded
text must equal both the native reply and the agent text. Only the explicitly
identified terminal EOS token is removed; there is no permissive text stripping.

Managed owner **067** completed normally. Its retained
`reports/native-token-integrity-001/qualification.json` passed the assessment of
**seven actual completed calls** from captured native-materials, fresh-biology
and adapter-validation prefixes. The pinned model vocabulary contains 151,936
tokens; the recorded EOS ID is 151645. Later or unfinished calls are outside this
point-in-time assessment.

Three retained changes failed their intended checks:

- An out-of-vocabulary generated ID was refused before detokenization.
- A different valid-vocabulary ID decoded to different text.
- Changed native and agent text disagreed with the unchanged token sequence.

The review freezes original call bytes plus deployment runtime, ready proof and
preparation metadata, closing the narrower report's missing metadata-hash
coverage. Every metadata/tokenizer request and reply is retained. It calls only
`/props`, `/v1/models`, `/tokenize` and `/detokenize`; it performs **no model
generation or physics**. Three focused software tests exercise known-EOS versus
token-limit boundaries, invalid IDs, substituted valid IDs and changed text.

This establishes consistency under the pinned tokenizer. It is not cryptographic
authentication of generation, scientific decision quality, useful rehearsal,
biological validity or proof of physical task completion.

```bash
vendor/IsaacLab/.venv/bin/python scripts/run_owned_command.py \
  --output reports/native-token-owner-FRESH -- \
  vendor/IsaacLab/.venv/bin/python scripts/qualify_native_token_integrity.py \
  --output reports/native-token-integrity-FRESH \
  --wire reports/native-quantized-program-campaign-001/model-wire \
  --wire reports/biology-agent-repeat-002/inference \
  --wire reports/native-cpu-adapter-validation-001/wire
```

Use fresh outputs and the same currently verified 30B service generation as the
source prefixes. The present assessor deliberately refuses to silently substitute
a restarted or different deployment. A prefix capture is not an assessment of
future calls added to the original campaign.
