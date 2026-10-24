"""Exploratory LLM material recommendation with real balance contact physics."""
import argparse
import hashlib
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/"scripts"))
from recorded_materials import RecordedCompression, DOI
from labenv.contact_replay import ContactRehearsal, DIAGNOSTIC_TOOLS
from labenv.materials_validity import MaterialsValidityMission

parser = argparse.ArgumentParser()
parser.add_argument("--model-path", required=True)
parser.add_argument("--evaluation-spec", type=Path, help="Frozen placement cases; separate from rehearsal fixtures")
args = parser.parse_args()
placement_spec = json.loads(args.evaluation_spec.read_text()) if args.evaluation_spec else None
cases = placement_spec["cases"] if placement_spec else [dict(id="development", offset_m=.003, supported_candidates=["candidate_A"])]
if placement_spec and (placement_spec["interface"] != "public_calculation_tool_v4" or
                       placement_spec["model_call_cap"] != 16 or placement_spec["output_token_cap_per_call"] != 384):
    raise ValueError("Frozen specification and implementation disagree")
stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+uuid.uuid4().hex[:6]
out = ROOT/"reports/runs"/("materials-agent-"+stamp)
out.mkdir(parents=True)
records = {}
for name, thickness in (("candidate_A", .7), ("candidate_B", 1.05)):
    source = RecordedCompression(campaign=1, n=6, theta=0, r=1.9, t=thickness)
    records[name] = dict(mass_kg=source.mass_kg, energy_J=float(source.parameters["toughness"]),
                         source="https://doi.org/"+DOI, record=source.member, hashes=source.hashes)
physics = json.loads((ROOT/"reports/balance-support/measurements.json").read_text())
report = dict(status="running", started_at_utc=datetime.now(timezone.utc).isoformat(),
              model_path=str(Path(args.model_path).resolve()), episodes=[],
              spec=dict(final_execution="live_weighing_and_published_energy_replay",
                        split="selected_development_stress_case", model_call_cap=16,
                        output_token_cap_per_call=384, rehearsal_batches=2,
                        conditions=["direct", "extra_reasoning", "rehearsal"],
                        interface_version="public_calculation_tool_v4"),
              limitations=["One selected source pair, one placement per condition, greedy generation.",
                           "Not a held-out or statistically powered comparison.",
                           "Scripted support actuator; no robot arm or simulated fracture.",
                           "Energy is published replay; rehearsal uses separate measured 8g fixtures.",
                           "Equal call/token caps; actual inference and simulation costs can differ."],
              records=records)

if placement_spec:
    report["placement_spec"] = placement_spec
    report["placement_spec_sha256"] = hashlib.sha256(args.evaluation_spec.read_bytes()).hexdigest()
    report["spec"]["split"] = "frozen_new_placements_same_source_pair"
    report["limitations"][0] = "One development source pair, four frozen placement/support combinations; greedy generation."

def save():
    temporary = out/"results.tmp"
    temporary.write_text(json.dumps(report, indent=2)+"\n")
    temporary.replace(out/"results.json")

save()
(out/"source").mkdir()
files = [Path(__file__), ROOT/"labenv/local_model.py", ROOT/"labenv/contact_replay.py",
         ROOT/"labenv/materials_validity.py", ROOT/"labenv/isaac_contact_fixture.py"]
for path in files:
    (out/"source"/path.name).write_bytes(path.read_bytes())
report["code_sha256"] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
try:
    from labenv.isaac_contact_fixture import IsaacContactFixture, LiveContactEpisode
    from labenv.local_model import LocalTextModel
    fixture = IsaacContactFixture()
    model = LocalTextModel(args.model_path)
    for condition in report["spec"]["conditions"]:
        for case in cases:
            def factory(candidate, record):
                return LiveContactEpisode(fixture, case["offset_m"], candidate in case["supported_candidates"], record["mass_kg"])
            mission = MaterialsValidityMission(records, factory)
            rehearsal = ContactRehearsal(physics["cases"][:2])
            tools = dict(DIAGNOSTIC_TOOLS,
                         select='{"action":"select","candidate":"candidate_A or candidate_B"} loads an unmeasured specimen.',
                         recommend='{"action":"recommend","candidate":"candidate_A or candidate_B","score_J_per_kg":number,"reason":"..."} submits your conclusion after both measurements.')
            tools["analyze"] = '{"action":"analyze","candidate":"candidate_A or candidate_B"} computes J/kg from that candidate’s released energy and measured mass. Read-only calculator; does not validate measurements.'
            tools["accept"] += " Also finalizes the active candidate and releases its corresponding published compression energy; then another candidate can be selected."
            if condition == "rehearsal":
                tools["rehearse"] = '{"action":"rehearse","plan":["inspect_support",...]} tests any 1–4 diagnostic actions on separate development fixtures. At most two batches; never changes final specimens.'
            messages = [dict(role="system", content=(
                "Operate a scientific measurement task. Return exactly one JSON action with a brief reason. "
                "Use evidence to decide what to measure and trust. You have 16 calls total. "
                "Tools: "+json.dumps(tools))),
                        dict(role="user", content=json.dumps(mission.observe()))]
            calls, trace = [], []
            for turn in range(16):
                if condition == "extra_reasoning" and turn == 0:
                    messages.append(dict(role="user", content="Use this call to reason about the experimental plan before acting."))
                call = model.infer(messages)
                calls.append(call)
                messages.append(dict(role="assistant", content=call["text"]))
                if condition == "extra_reasoning" and turn == 0:
                    messages.append(dict(role="user", content="Now choose one JSON action."))
                    continue
                try:
                    raw = call["text"].strip()
                    if raw.startswith("```"):
                        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
                    command = json.loads(raw)
                    if not isinstance(command, dict):
                        raise ValueError("Action must be an object")
                    if command.get("action") == "rehearse" and condition == "rehearsal":
                        feedback = rehearsal.run(command.get("plan"))
                    else:
                        feedback = mission.step(command)
                except (ValueError, TypeError, IndexError):
                    command = {"action": "invalid_output"}
                    feedback = {"rejected": "Return a valid JSON action object."}
                trace.append(dict(action=command.get("action"), request=command, feedback=feedback,
                                  observation=mission.observe()))
                messages.append(dict(role="user", content=json.dumps(
                    dict(feedback=feedback, observation=mission.observe()))))
                if mission.finished:
                    break
            score = mission.score()
            report["episodes"].append(dict(condition=condition, fixture="BEAR_pair_"+case["id"],
                                           initial_state=case["id"],
                                           calls=calls, trace=trace, messages=messages, score=score))
            save()
            print(condition, case["id"], score, flush=True)
    report.update(status="completed", physics_steps=fixture.physics_steps)
except Exception as exc:
    report.update(status="failed", error=repr(exc))
    raise
finally:
    report["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    save()
    print(out, flush=True)
    app.close()
