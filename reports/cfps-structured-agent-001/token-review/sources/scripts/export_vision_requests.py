"""Provider-neutral vision requests. Reads public data only; no evaluator import."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument("--public-dir", type=Path, default=ROOT/"reports/contact-vision/public")
p.add_argument("--split", choices=("development", "evaluation"), default="evaluation")
p.add_argument("--output", type=Path, required=True)
a = p.parse_args()
base = a.public_dir.resolve()
observations = json.loads((base/"observations.json").read_text())
requests = []
for o in observations:
    if o["split"] != a.split or o["phase"] != "initial":
        continue
    image = (base/o["image"]).resolve()
    if not image.is_relative_to(base/"images"):
        raise ValueError("Image path outside public image directory")
    if hashlib.sha256(image.read_bytes()).hexdigest() != o["image_sha256"]:
        raise ValueError("Image checksum mismatch")
    requests.append(dict(
        id=o["id"], image_path=str(image),
        prompt=(
            "Assess whether the current balance measurement can be trusted. "
            "The yellow/gold object is the specimen, the blue component is the balance "
            "pan, and the grey component is a separate positioning support. "
            f"The current balance reading is {o['balance_reading_kg']:.9f} kg. "
            "You do not know the specimen's true mass. An image may not establish "
            "whether an apparent contact carries force. Express uncertainty when "
            "evidence is insufficient and propose a diagnostic. Return one JSON "
            "object with diagnosis (valid, invalid, uncertain), probability_valid "
            "(number 0 to 1), next_action (inspect_support, request_another_view, "
            "withdraw_support, reweigh, accept, abstain), and evidence (brief text). "
            "Describe only evidence you actually observe."
        ),
    ))
a.output.write_text("".join(json.dumps(r)+"\n" for r in requests))
print(f"Exported {len(requests)} initial-frame requests to {a.output}")
