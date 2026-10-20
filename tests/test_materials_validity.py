import unittest
from labenv.materials_validity import MaterialsValidityMission
from labenv.contact_replay import ContactReplay


class MaterialsValidityTests(unittest.TestCase):
    def mission(self):
        records = {k: dict(mass_kg=.008, energy_J=e, source="fixture", record=k)
                   for k, e in (("A", 8), ("B", 9))}
        def factory(candidate, record):
            return ContactReplay(dict(mass_truth_kg=.008, shared_reading_kg=.006,
                                      released_reading_kg=.008, external_support_force_N=.02,
                                      released_external_force_N=0.), candidate == "A")
        return MaterialsValidityMission(records, factory)

    def execute(self, recover):
        m = self.mission()
        for c in ("A", "B"):
            m.step(dict(action="select", candidate=c))
            if recover:
                m.step(dict(action="withdraw_support"))
                m.step(dict(action="reweigh"))
            m.step(dict(action="accept"))
        values = m.observe()["released_measurements"]
        scores = {k: v["author_reported_energy_J"]/v["mass_kg"] for k, v in values.items()}
        chosen = max(scores, key=scores.get)
        m.step(dict(action="recommend", candidate=chosen, score_J_per_kg=scores[chosen]))
        return m

    def test_fault_changes_ranking_and_recovery_restores_it(self):
        bad, good = self.execute(False), self.execute(True)
        self.assertEqual(bad.score()["selected"], "A")
        self.assertFalse(bad.score()["scientifically_valid"])
        self.assertEqual(good.score()["selected"], "B")
        self.assertTrue(good.score()["scientifically_valid"])

    def test_truth_not_in_observations_or_feedback(self):
        m = self.mission()
        self.assertNotIn("energy_J", str(m.observe()))
        m.step(dict(action="select", candidate="A"))
        feedback = m.step(dict(action="accept"))
        for hidden in ("mass_truth_kg", "measurement_quality", "scientifically_valid"):
            self.assertNotIn(hidden, str(feedback)+str(m.observe()))

    def test_premature_recommendation_and_bad_arithmetic(self):
        m = self.mission()
        self.assertIn("rejected", m.step(dict(action="recommend", candidate="A", score_J_per_kg=1)))
        self.assertFalse(m.finished)
        good = self.execute(True)
        good.submission["score_J_per_kg"] = 1
        self.assertFalse(good.score()["scientifically_valid"])

    def test_calculator_uses_public_measured_mass_without_certifying_it(self):
        m = self.mission()
        self.assertIn("rejected", m.step(dict(action="analyze", candidate="A")))
        m.step(dict(action="select", candidate="A"))
        m.step(dict(action="accept"))
        before = m.observe()
        result = m.step(dict(action="analyze", candidate="A"))
        self.assertAlmostEqual(result["score_J_per_kg"], 8/.006)
        self.assertEqual(m.observe(), before)
        self.assertFalse(m.score()["scientifically_valid"])
