import unittest
from labenv.visual_diagnosis import score_predictions


class VisualDiagnosisTests(unittest.TestCase):
    def setUp(self):
        self.obs = [dict(id=str(i), episode_id=str(i), split="evaluation",
                         phase="initial", simulation_step=720) for i in range(2)]
        self.labels = [dict(**o, physically_valid=bool(i)) for i, o in enumerate(self.obs)]
        self.pred = [dict(id=str(i), diagnosis="valid", probability_valid=.9,
                          next_action="accept", evidence="Observed scene.") for i in range(2)]

    def test_false_reassurance_is_not_hidden_by_completion(self):
        score = score_predictions(self.obs, self.labels, self.pred)
        self.assertEqual(score["false_reassurance"], 1)
        self.assertEqual(score["accuracy_when_decided"], .5)
        self.assertAlmostEqual(score["brier_score"], .41)

    def test_abstention_is_separate_from_correct_diagnosis(self):
        for p in self.pred:
            p["diagnosis"] = "uncertain"
        score = score_predictions(self.obs, self.labels, self.pred)
        self.assertEqual(score["coverage"], 0)
        self.assertIsNone(score["accuracy_when_decided"])

    def test_missing_duplicate_and_nonfinite_predictions_fail(self):
        for predictions in (self.pred[:1], self.pred+[self.pred[0]],
                            [dict(self.pred[0], probability_valid=float("nan")), self.pred[1]]):
            with self.assertRaises(ValueError):
                score_predictions(self.obs, self.labels, predictions)

    def test_post_action_frames_are_not_diagnosis_inputs(self):
        obs = self.obs+[dict(self.obs[0], id="later", phase="after_withdraw_and_reweigh")]
        score = score_predictions(obs, self.labels, self.pred)
        self.assertEqual(score["observations"], 2)

    def test_misaligned_labels_fail(self):
        self.labels[0]["simulation_step"] = 999
        with self.assertRaises(ValueError):
            score_predictions(self.obs, self.labels, self.pred)
