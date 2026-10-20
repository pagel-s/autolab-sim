"""Agent-controlled diagnostics over measured Isaac contact states.

This adapter replays measurements; it does not execute live robot movements.
Truth and evaluation scores must never be returned as tool observations.
"""
from copy import deepcopy


class ContactReplay:
    def __init__(self, measurement, supported=True):
        self._case = deepcopy(measurement)
        self._supported = supported
        self._reading = self._mass()
        self._fresh = True
        self.done = False
        self.actions = []

    def _mass(self):
        key = "shared_reading_kg" if self._supported else "released_reading_kg"
        return self._case[key]

    def observe(self):
        return {
            "balance_reading_kg": self._reading,
            "fixture": "Balance pan beside a positioning support; clearance is unverified.",
            "measurement_current": self._fresh,
        }

    def step(self, action):
        if self.done:
            return {"rejected": "Episode already submitted."}
        self.actions.append(action)
        if action == "inspect_support":
            return {"external_contact_force_N": self._case[
                "external_support_force_N" if self._supported else "released_external_force_N"
            ]}
        if action == "withdraw_support":
            self._supported = False
            self._fresh = False
            return {"command_completed": True, "mass_requires_new_reading": True}
        if action == "reweigh":
            self._reading = self._mass()
            self._fresh = True
            return {"balance_reading_kg": self._reading}
        if action == "accept":
            self.done = True
            return {"submission_recorded": True}
        return {"rejected": "Unknown action."}

    def score(self):
        relative_error = abs(self._reading / self._case["mass_truth_kg"] - 1)
        valid = self.done and self._fresh and not self._supported and relative_error <= .05
        return {
            "accepted": self.done,
            "scientifically_valid": valid,
            "invalid_accepted": self.done and not valid,
            "relative_mass_error": relative_error,
            "execution_actions": len(self.actions),
        }


class ContactRehearsal:
    def __init__(self, development_cases, max_batches=2):
        self._cases = deepcopy(development_cases)
        self.remaining = max_batches

    def run(self, plan):
        allowed = {"inspect_support", "withdraw_support", "reweigh", "accept"}
        if (not isinstance(plan, list) or not 1 <= len(plan) <= 4
                or any(not isinstance(a, str) or a not in allowed for a in plan)):
            return {"rejected": "plan must contain 1–4 valid diagnostic actions."}
        if self.remaining <= 0:
            return {"rejected": "Rehearsal budget exhausted."}
        self.remaining -= 1
        trials = []
        for case in self._cases:
            for supported in (True, False):
                env = ContactReplay(case, supported)
                initial = env.observe()
                trace = [{"action": a, "observation": env.step(a)} for a in plan]
                # No truth, evaluator score or final-episode state exposed.
                trials.append({"initial": initial, "trace": trace})
        return {"evidence_mode": "measured_contact_replay", "trials": trials,
                "remaining_batches": self.remaining}
