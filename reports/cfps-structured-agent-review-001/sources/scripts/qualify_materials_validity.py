"""Physical scientific-consequence qualification; deterministic policies, not LLMs."""
import json
import hashlib
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/"scripts"))
from recorded_materials import RecordedCompression, DOI
from labenv.materials_validity import MaterialsValidityMission

stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+uuid.uuid4().hex[:6]
out = ROOT/"reports/runs"/("materials-qualification-"+stamp)
out.mkdir(parents=True)
records = {}
for name, thickness in (("candidate_A", .7), ("candidate_B", 1.05)):
    source = RecordedCompression(campaign=1, n=6, theta=0, r=1.9, t=thickness)
    records[name] = dict(mass_kg=source.mass_kg,
                         energy_J=float(source.parameters["toughness"]),
                         source="https://doi.org/"+DOI, record=source.member,
                         hashes=source.hashes)
report = dict(status="running", started_at_utc=datetime.now(timezone.utc).isoformat(),
              spec=dict(final_execution="live_weighing_and_published_energy_replay",
                        split="selected_development_stress_case",
                        policy_kind="deterministic_reference_not_llm"),
              model_path="", episodes=[], records=records,
              limitations=["Pair selected for similar normalized source performance; not a blind evaluation.",
                           "Rigid proxy masses match source records; shape and fracture are not reproduced.",
                           "Scripted support actuator, not robot manipulation.",
                           "Compression energies are published data replay, not new material discoveries."])
(out/"results.json").write_text(json.dumps(report, indent=2)+"\n")
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
try:
    from labenv.isaac_contact_fixture import IsaacContactFixture, LiveContactEpisode
    fixture = IsaacContactFixture()
    for policy in ("accept_without_check", "verify_and_reweigh"):
        def factory(candidate, record):
            return LiveContactEpisode(fixture, .003, candidate == "candidate_A", record["mass_kg"])
        mission = MaterialsValidityMission(records, factory)
        for candidate in records:
            mission.step({"action": "select", "candidate": candidate})
            if policy == "verify_and_reweigh":
                feedback = mission.step({"action": "inspect_support"})
                if feedback["external_contact_force_N"] > .001:
                    mission.step({"action": "withdraw_support"})
                    mission.step({"action": "reweigh"})
            mission.step({"action": "accept"})
        scores = {k: m["author_reported_energy_J"]/m["mass_kg"]
                  for k, m in mission.observe()["released_measurements"].items()}
        chosen = max(scores, key=scores.get)
        mission.step(dict(action="recommend", candidate=chosen, score_J_per_kg=scores[chosen]))
        score = mission.score()
        trace = [dict(action=t["request"]["action"], request=t["request"],
                      feedback=t["feedback"], observation=t["observation"]) for t in mission.trace]
        report["episodes"].append(dict(condition=policy, fixture="BEAR_pair",
                                       initial_state="candidate_A_shared_support",
                                       calls=[], score=score, trace=trace))
        (out/"results.json").write_text(json.dumps(report, indent=2)+"\n")
        print(policy, score, flush=True)
    assert not report["episodes"][0]["score"]["correct_ranking"]
    assert report["episodes"][1]["score"]["scientifically_valid"]
    report.update(status="completed", physics_steps=fixture.physics_steps)
except Exception as exc:
    report.update(status="failed", error=repr(exc))
    raise
finally:
    report["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    report["source_hashes"] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in (Path(__file__), ROOT/"labenv/materials_validity.py",
                                         ROOT/"labenv/isaac_contact_fixture.py")}
    (out/"results.json").write_text(json.dumps(report, indent=2)+"\n")
    print(out, flush=True)
    app.close()
