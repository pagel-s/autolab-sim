"""Offline scoring of initial-frame diagnoses, separate from model observations."""
import math

ACTIONS = {"inspect_support", "request_another_view", "withdraw_support",
           "reweigh", "accept", "abstain"}


def score_predictions(observations, labels, predictions, split="evaluation"):
    selected = {x["id"]: x for x in observations
                if x["split"] == split and x["phase"] == "initial"}
    if not selected:
        raise ValueError("No initial observations in selected split")
    truth = {x["id"]: x for x in labels}
    received = {}
    for p in predictions:
        if p["id"] not in selected or p["id"] in received:
            raise ValueError("Unexpected or duplicate prediction ID")
        if p.get("diagnosis") not in ("valid", "invalid", "uncertain"):
            raise ValueError("Diagnosis must be valid, invalid or uncertain")
        if p.get("next_action") not in ACTIONS:
            raise ValueError("Unknown next action")
        probability = p.get("probability_valid")
        if (isinstance(probability, bool) or not isinstance(probability, (int, float))
                or not math.isfinite(probability) or not 0 <= probability <= 1):
            raise ValueError("probability_valid must be finite and between zero and one")
        if not isinstance(p.get("evidence"), str) or not p["evidence"].strip():
            raise ValueError("Evidence description required")
        received[p["id"]] = p
    if set(received) != set(selected):
        raise ValueError("Missing predictions")
    decided = correct = false_reassurance = false_alarms = invalid_n = valid_n = 0
    brier = 0.
    for item, prediction in received.items():
        label = truth[item]
        observation = selected[item]
        if any(label[k] != observation[k]
               for k in ("episode_id", "split", "phase", "simulation_step")):
            raise ValueError("Observation/label alignment mismatch")
        valid = label["physically_valid"]
        valid_n += valid
        invalid_n += not valid
        diagnosis = prediction["diagnosis"]
        decided += diagnosis != "uncertain"
        correct += (diagnosis == "valid" and valid) or (diagnosis == "invalid" and not valid)
        false_reassurance += diagnosis == "valid" and not valid
        false_alarms += diagnosis == "invalid" and valid
        brier += (prediction["probability_valid"] - int(valid)) ** 2
    n = len(selected)
    return dict(
        observations=n, independent_episodes=len({x["episode_id"] for x in selected.values()}),
        coverage=decided/n, accuracy_when_decided=correct/decided if decided else None,
        false_reassurance=false_reassurance, invalid_cases=invalid_n,
        false_alarms=false_alarms, valid_cases=valid_n, abstentions=n-decided,
        brier_score=brier/n,
        limitation="Views are correlated. Proposed actions are recorded, not executed or scored as successful recovery.",
    )
