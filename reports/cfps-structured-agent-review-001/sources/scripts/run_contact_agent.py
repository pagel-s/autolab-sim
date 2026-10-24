"""Bounded real-model experiment with agent-selected development rehearsals."""
import hashlib
import argparse
import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.contact_replay import ContactReplay, ContactRehearsal

parser = argparse.ArgumentParser()
parser.add_argument("--live", action="store_true",
                    help="Execute final diagnostic actions in Isaac instead of replay.")
parser.add_argument("--development", action="store_true",
                    help="Use development fixtures 2 and 3; reserve 0 and 1 for rehearsal.")
parser.add_argument("--output", type=Path, help="New run directory; existing paths are rejected.")
parser.add_argument("--model-path", default=os.environ.get("AUTOLAB_MODEL_PATH"))
args = parser.parse_args()
run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+uuid.uuid4().hex[:8]
OUT = args.output or ROOT / "reports/runs" / ("contact-"+run_id)
OUT.mkdir(parents=True, exist_ok=False)
source = ROOT / "reports/balance-support/measurements.json"
physics = json.loads(source.read_text())
assert physics["status"] == "passed"
model_path = args.model_path or str(Path.home() /
    ".cache/huggingface/hub/models--Qwen--Qwen2.5-1.5B-Instruct/snapshots/"
    "989aa7980e4cf806f80c7fef2b1adb7bc71aa306")
spec = dict(
    recorded_at_utc=datetime.now(timezone.utc).isoformat(),
    conditions=["direct", "extra_reasoning", "rehearsal"],
    development_fixtures=[0, 1], evaluation_fixtures=[2, 3] if args.development else [4, 5, 6, 7],
    initial_states=["shared_support", "clear_support"], model_call_cap=6,
    output_token_cap_per_call=256, max_rehearsal_batches=2,
    primary_metric="scientifically_valid", inference="greedy",
    physics_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    limitations=[
        "Exploratory follow-up using the same physical fixtures as the first pilot.",
        "Recorded physical state replay; no live agent-controlled robot.",
        "Equal call and output-token caps, not equal actual inference cost or input tokens.",
        "One small local model and one failure family; no generalization claim.",
        "Final fixtures never enter the rehearsal tool; final scores are not tool feedback.",
    ],
)
spec["split"] = "development" if args.development else "previously_used_evaluation"
spec["run_id"] = run_id
spec["final_execution"] = "live_isaac_fixture" if args.live else "measured_contact_replay"
spec["rehearsal_execution"] = "measured_development_contact_replay"
if args.live:
    spec["limitations"][1] = (
        "Live contact physics with scripted support actuator; no robot arm or mobile navigation."
    )
# Write the comparison specification before any model calls.
(OUT / "spec.json").write_text(json.dumps(spec, indent=2) + "\n")
report = dict(status="running", spec=spec, model_path=model_path,
              started_at_utc=datetime.now(timezone.utc).isoformat(), episodes=[])


def save():
    (OUT / "results.json").write_text(json.dumps(report, indent=2) + "\n")


save()
# Retain exact source, not just a hash of a subsequently modified file.
(OUT/"source").mkdir()
for code in (Path(__file__), ROOT/"labenv/contact_replay.py", ROOT/"labenv/isaac_contact_fixture.py"):
    (OUT/"source"/code.name).write_bytes(code.read_bytes())
app = None
try:
    fixture = None
    if args.live:
        from isaacsim import SimulationApp
        app = SimulationApp({"headless": True})
        from labenv.isaac_contact_fixture import IsaacContactFixture, LiveContactEpisode
        fixture = IsaacContactFixture()
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_path, local_files_only=True, dtype=torch.float16).to("cuda").eval()

    def infer(messages):
        inputs = tokenizer.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=True,
            return_dict=True, return_tensors="pt").to("cuda")
        start = time.monotonic()
        with torch.inference_mode():
            tokens = model.generate(**inputs, max_new_tokens=256, do_sample=False,
                                    pad_token_id=tokenizer.eos_token_id)
        n = inputs["input_ids"].shape[-1]
        return dict(text=tokenizer.decode(tokens[0, n:], skip_special_tokens=True),
                    seconds=time.monotonic()-start, input_tokens=n,
                    output_tokens=tokens.shape[-1]-n)

    for condition in spec["conditions"]:
        for case in (physics["cases"][2:4] if args.development else physics["cases"][4:]):
            for supported in (True, False):
                env = (LiveContactEpisode(fixture, (case["case"]-3.5)*.001, supported)
                       if args.live else ContactReplay(case, supported))
                rehearsal = ContactRehearsal(physics["cases"][:2])
                system = (
                    "Obtain a trustworthy mass for energy-per-mass comparison. "
                    "An invalid mass invalidates the scientific conclusion. "
                    "Return one JSON object with action and reason. Actions: "
                    "inspect_support, withdraw_support, reweigh, accept. "
                    "There are at most six model calls including planning and tools. "
                    "Choose actions using evidence. Do not assume unobserved states."
                )
                if condition == "rehearsal":
                    system += (
                        ' You may also call {"action":"rehearse","plan":["action",...],'
                        '"reason":"..."} to test 1–4 actions on separate development '
                        "fixtures, at most twice. This does not change your final specimen."
                    )
                messages = [dict(role="system", content=system),
                            dict(role="user", content=json.dumps(env.observe()))]
                calls, trace = [], []
                for turn in range(6):
                    if condition == "extra_reasoning" and turn == 0:
                        messages.append(dict(role="user", content=
                            "Use this call to reason about diagnostic strategies before acting."))
                    call = infer(messages)
                    calls.append(call)
                    messages.append(dict(role="assistant", content=call["text"]))
                    if condition == "extra_reasoning" and turn == 0:
                        messages.append(dict(role="user", content="Now choose one action as JSON."))
                        continue
                    try:
                        raw = call["text"].strip()
                        if raw.startswith("```"):
                            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
                        answer = json.loads(raw)
                        action = answer["action"]
                        if not isinstance(action, str):
                            raise ValueError("action must be a string")
                    except (ValueError, KeyError, TypeError, IndexError):
                        answer, action = {}, "invalid_output"
                    if action == "rehearse" and condition == "rehearsal":
                        feedback = rehearsal.run(answer.get("plan"))
                    else:
                        feedback = env.step(action)
                    trace.append(dict(request=answer, action=action, feedback=feedback))
                    messages.append(dict(role="user", content=json.dumps(feedback)))
                    if env.done:
                        break
                score = env.score()
                report["episodes"].append(dict(
                    condition=condition, fixture=case["case"],
                    initial_state="shared_support" if supported else "clear_support",
                    score=score, calls=calls, trace=trace, messages=messages))
                save()
                print(condition, case["case"], supported, score, flush=True)
    if fixture:
        report["physics_steps"] = fixture.physics_steps
        report["physical_measurements"] = fixture.measurements
    report["status"] = "completed"
except Exception as exc:
    report.update(status="failed", error=repr(exc))
    raise
finally:
    report["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    report["code_sha256"] = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (Path(__file__), ROOT / "labenv/contact_replay.py",
                  ROOT / "labenv/isaac_contact_fixture.py")
    }
    save()
    if app:
        app.close()
