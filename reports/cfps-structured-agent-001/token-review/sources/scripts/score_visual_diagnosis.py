"""Score external vision-model outputs without exposing labels to that model."""
import argparse
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.visual_diagnosis import score_predictions

p = argparse.ArgumentParser()
p.add_argument("predictions", help="JSON list with id, diagnosis, probability_valid, next_action, evidence")
p.add_argument("--split", choices=("development", "evaluation"), default="evaluation")
p.add_argument("--dataset", type=Path, default=ROOT/"reports/contact-vision")
p.add_argument("--output", type=Path, required=True)
a = p.parse_args()
result = score_predictions(
    json.loads((a.dataset/"public/observations.json").read_text()),
    json.loads((a.dataset/"evaluator/labels.json").read_text()),
    json.loads(Path(a.predictions).read_text()), a.split)
a.output.write_text(json.dumps(result, indent=2)+"\n")
print(json.dumps(result, indent=2))
