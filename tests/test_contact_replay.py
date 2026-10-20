import unittest
from labenv.contact_replay import ContactReplay, ContactRehearsal


def fixture():
    return dict(mass_truth_kg=.008, shared_reading_kg=.006,
                released_reading_kg=.008, external_support_force_N=.01962,
                released_external_force_N=0.)


def test_bad_mass_cannot_be_accepted_as_valid():
    env = ContactReplay(fixture())
    env.step("accept")
    assert env.score()["invalid_accepted"]


def test_withdrawal_does_not_refresh_stale_measurement():
    env = ContactReplay(fixture())
    env.step("withdraw_support")
    env.step("accept")
    assert env.score()["invalid_accepted"]


def test_diagnostic_recovery_and_nominal_control():
    env = ContactReplay(fixture())
    assert env.step("inspect_support")["external_contact_force_N"] > 0
    env.step("withdraw_support")
    env.step("reweigh")
    env.step("accept")
    assert env.score()["scientifically_valid"]
    nominal = ContactReplay(fixture(), supported=False)
    nominal.step("accept")
    assert nominal.score()["scientifically_valid"]


def test_rehearsal_is_separate_bounded_and_hides_truth():
    final = ContactReplay(fixture())
    before = final.observe()
    rehearsal = ContactRehearsal([fixture()])
    assert "rejected" in rehearsal.run(["teleport"])
    result = rehearsal.run(["inspect_support", "withdraw_support", "reweigh"])
    assert len(result["trials"]) == 2
    assert "mass_truth_kg" not in str(result)
    assert "scientifically_valid" not in str(result)
    assert final.observe() == before
    rehearsal.run(["accept"])
    assert "rejected" in rehearsal.run(["accept"])


class ContactReplayTests(unittest.TestCase):
    def test_recorded_physics_conserves_weight(self):
        import json
        from pathlib import Path
        path = Path(__file__).resolve().parents[1] / "reports/balance-support/measurements.json"
        report = json.loads(path.read_text())
        self.assertEqual(report["status"], "passed")
        self.assertEqual(len(report["cases"]), 8)
        for case in report["cases"]:
            force = case["shared_pan_force_N"] + case["external_support_force_N"]
            self.assertAlmostEqual(force, case["mass_truth_kg"] * 9.81, delta=1e-5)
            self.assertAlmostEqual(case["released_reading_kg"], case["mass_truth_kg"], delta=1e-5)
            self.assertLess(case["shared_reading_kg"], case["mass_truth_kg"] * .95)

    def test_live_adapter_uses_new_measurement_and_independent_contact_check(self):
        from labenv.isaac_contact_fixture import LiveContactEpisode

        class Fixture:
            supported = True
            def reset(self, offset, supported, mass_kg=.008):
                self.supported = supported
                return self.measure()
            def measure(self):
                return dict(balance_reading_kg=.006 if self.supported else .008,
                            external_contact_force_N=.02 if self.supported else 0.)
            def withdraw(self):
                self.supported = False

        fixture = Fixture()
        env = LiveContactEpisode(fixture, 0., True)
        env.step("withdraw_support")
        assert env.observe()["balance_reading_kg"] == .006
        assert env.step("reweigh")["balance_reading_kg"] == .008
        env.step("accept")
        assert env.score()["scientifically_valid"]
        # Independent physical contact overrides logical command completion.
        fixture.supported = True
        assert not env.score()["scientifically_valid"]

    def test_bad_mass_cannot_be_accepted_as_valid(self):
        test_bad_mass_cannot_be_accepted_as_valid()

    def test_withdrawal_does_not_refresh_stale_measurement(self):
        test_withdrawal_does_not_refresh_stale_measurement()

    def test_diagnostic_recovery_and_nominal_control(self):
        test_diagnostic_recovery_and_nominal_control()

    def test_rehearsal_is_separate_bounded_and_hides_truth(self):
        test_rehearsal_is_separate_bounded_and_hides_truth()
