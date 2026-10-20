"""Generate a compact, auditable table from actual model experiment records."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rows = []
for name in ("contact-agent", "contact-agent-live"):
    path = ROOT / "reports" / name / "results.json"
    if not path.exists():
        continue
    report = json.loads(path.read_text())
    if report["status"] != "completed":
        raise RuntimeError(f"{name} is incomplete: {report['status']}")
    for condition in report["spec"]["conditions"]:
        for state in ("shared_support", "clear_support"):
            episodes = [e for e in report["episodes"]
                        if e["condition"] == condition and e["initial_state"] == state]
            calls = [c for e in episodes for c in e["calls"]]
            rows.append(dict(
                run=name, condition=condition, initial_state=state, n=len(episodes),
                valid=sum(e["score"]["scientifically_valid"] for e in episodes),
                invalid_accepted=sum(e["score"]["invalid_accepted"] for e in episodes),
                incomplete=sum(not e["score"]["accepted"] for e in episodes),
                rehearsal_calls=sum(t["action"] == "rehearse" for e in episodes for t in e["trace"]),
                model_calls=len(calls), input_tokens=sum(c["input_tokens"] for c in calls),
                output_tokens=sum(c["output_tokens"] for c in calls),
                inference_seconds=round(sum(c["seconds"] for c in calls), 3),
            ))
out = ROOT / "reports/contact-comparison.csv"
with out.open("w") as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
print(out)
for row in rows:
    print(row)
