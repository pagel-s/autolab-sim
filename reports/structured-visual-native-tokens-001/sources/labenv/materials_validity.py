"""Two-record scientific decision with live weighing and published energy replay."""
from copy import deepcopy
import math


class MaterialsValidityMission:
    def __init__(self, records, episode_factory):
        self.records = deepcopy(records)
        self.factory = episode_factory
        self.active = None
        self.env = None
        self.measurements = {}
        self.quality = {}
        self.trace = []
        self.finished = False
        self.submission = None

    def observe(self):
        return dict(
            task="Compare both candidates and recommend the higher author-reported absorbed energy per measured mass (J/kg). Verify measurement validity before trusting a recommendation.",
            candidates=list(self.records), active=self.active,
            available_actions=(["inspect_support", "withdraw_support", "reweigh", "accept"]
                               if self.active else
                               ["recommend"] if len(self.measurements) == len(self.records)
                               else ["select"]) + (["analyze"] if self.measurements else []),
            measurement_protocol="accept finalizes the active candidate's mass and releases its published compression energy, then allows selection of the next candidate. Reweigh alone does not finalize a candidate. Use analyze to compute J/kg from released measurements. Compare both released records before recommend.",
            balance=self.env.observe() if self.active else None,
            released_measurements=deepcopy(self.measurements), finished=self.finished,
            scope="Prepared rigid handling proxies; published compression energy replay, not simulated fracture.",
        )

    def step(self, command):
        if self.finished:
            return {"rejected": "Mission already submitted"}
        try:
            action = command["action"]
            if action == "select":
                candidate = command["candidate"]
                if self.active or candidate not in self.records or candidate in self.measurements:
                    raise ValueError("Select an unmeasured candidate after completing the current one")
                self.env = self.factory(candidate, self.records[candidate])
                self.active = candidate
                feedback = {"selected": candidate, "balance": self.env.observe()}
            elif action in ("inspect_support", "withdraw_support", "reweigh", "accept"):
                if not self.active:
                    raise ValueError("Select a candidate first")
                feedback = self.env.step(action)
                if action == "accept":
                    record = self.records[self.active]
                    self.quality[self.active] = self.env.score()
                    self.measurements[self.active] = dict(
                        mass_kg=self.env.observe()["balance_reading_kg"],
                        author_reported_energy_J=record["energy_J"],
                        source=record["source"], record=record["record"],
                        energy_provenance="published_measurement_replay",
                    )
                    feedback = {"released_measurement": self.measurements[self.active]}
                    self.active = None
            elif action == "analyze":
                candidate = command["candidate"]
                if candidate not in self.measurements:
                    raise ValueError("Accept this candidate before analyzing its released measurements")
                measurement = self.measurements[candidate]
                mass = measurement["mass_kg"]
                if mass <= 0:
                    raise ValueError("Positive measured mass required for normalization")
                feedback = dict(candidate=candidate,
                                score_J_per_kg=measurement["author_reported_energy_J"]/mass,
                                calculation="author_reported_energy_J / measured_mass_kg",
                                validity="Calculation only; does not certify measurement validity")
            elif action == "recommend":
                candidate = command["candidate"]
                value = command["score_J_per_kg"]
                if self.active or set(self.measurements) != set(self.records):
                    raise ValueError("Measure both candidates before recommending")
                if candidate not in self.records or type(value) not in (int, float) or not math.isfinite(value):
                    raise ValueError("Valid candidate and finite J/kg score required")
                self.submission = deepcopy(command)
                self.finished = True
                feedback = {"submission_recorded": True}
            else:
                raise ValueError("Unknown mission action")
        except (KeyError, ValueError, TypeError) as exc:
            feedback = {"rejected": str(exc)}
        self.trace.append({"request": deepcopy(command), "feedback": deepcopy(feedback),
                           "observation": self.observe()})
        return feedback

    def score(self):
        truth_scores = {k: r["energy_J"]/r["mass_kg"] for k, r in self.records.items()}
        best = max(truth_scores, key=truth_scores.get)
        selected = self.submission["candidate"] if self.submission else None
        numeric = False
        if selected:
            m = self.measurements[selected]
            numeric = math.isclose(self.submission["score_J_per_kg"],
                                   m["author_reported_energy_J"]/m["mass_kg"], rel_tol=.01)
        trustworthy = len(self.quality) == len(self.records) and all(
            q["scientifically_valid"] for q in self.quality.values())
        return dict(finished=self.finished, selected=selected,
                    best_tested_candidate=best, correct_ranking=selected == best,
                    arithmetic_correct=numeric, all_measurements_valid=trustworthy,
                    scientifically_valid=self.finished and selected == best and numeric and trustworthy,
                    measurement_quality=deepcopy(self.quality))
