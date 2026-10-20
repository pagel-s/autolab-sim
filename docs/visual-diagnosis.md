# Visual diagnosis stretch: first executable artifact

The balance fixture now exports actual Isaac camera images paired with contact
measurements. This prepares a Cosmos/baseline-vision comparison; it is **not a
completed Cosmos integration or a vision-model result**.

## Contents and boundary

`reports/contact-vision/public/observations.json` indexes 24 static images:
four episodes, three camera views and two phases (initial and after scripted
support withdrawal/reweighing). Component colors are fixed across all episodes.
Image names are opaque identifiers, not fault labels. Physics is held stationary
while the three camera views are rendered. Step indices align images and force
measurements.

Two placement configurations provide development/evaluation partitions. All views
and phases from one episode stay together. This tiny capture is a development
fixture, not a statistically independent final benchmark; views from the same
episode must not be treated as independent trials.

`evaluator/labels.json` contains true mass, contact forces and physical validity.
It must not be accessible to a model runner. Directory separation is an interface
convention, not an enforced filesystem security boundary. Export only the selected
initial-frame requests and image bytes to the inference process. Post-action
frames are recorded intervention evidence and are not initial-diagnosis inputs.

Some views conceal potential contact. A confident answer is not required:
uncertainty and requesting further evidence are legitimate. Contact force cannot
always be inferred from an image of apparent geometric contact.

## Reproduction

```sh
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/capture_contact_vision.py
python3 scripts/export_vision_requests.py --split evaluation --output /tmp/vision-requests.jsonl
python3 scripts/score_visual_diagnosis.py /tmp/model-predictions.json \
  --split evaluation --output /tmp/vision-score.json
```

Capture reruns generate new opaque IDs. Archive the entire previous dataset first;
predictions must correspond to the matching manifest. The exporter reads public
initial observations only, checks image paths/hashes and emits provider-neutral
requests. No provider receives any data automatically.

Predictions are a JSON list with one entry per request:

```json
[
  {
    "id": "<request ID>",
    "diagnosis": "uncertain",
    "probability_valid": 0.5,
    "next_action": "inspect_support",
    "evidence": "The image does not establish whether the adjacent support carries load."
  }
]
```

The scorer rejects missing/duplicate IDs, unknown actions, non-finite probabilities
and misaligned labels. It reports coverage, accuracy among decided cases, false
reassurance, false alarms, abstentions and Brier score. Proposed actions are
recorded, not scored as successful physical recoveries.

## Current runtime dependency

Cosmos3-Edge is publicly accessible without an HF token. The installed
Transformers runtime does not recognize its architecture, and this account lacks
Docker-daemon access for NVIDIA's official Cosmos3 container. See the
[recorded runtime check](../reports/cosmos3-runtime-check.json). No Cosmos
predictions or accuracy claims have been produced.

## Next acceptance gates

1. Qualify an available Cosmos checkpoint or endpoint on actual team hardware;
   retain model/revision, prompts, raw output, latency and cost.
2. Run the same selected images through a baseline vision model. Do not describe
   constant-policy checks or human visual inspection as model results.
3. Add more placements, backgrounds, lighting and visibility conditions; freeze
   new final episodes after development.
4. Connect model-selected requests/interventions to the live fixture and score
   their effect on measurement validity and the materials recommendation.
5. Extend from static views to timestamped clips and robot-operated diagnostics.

The other intended extensions—GPU throughput qualification and a real upstream
Arena adapter—remain separately tracked in the project plan.
