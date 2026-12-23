import sys
import unittest

import numpy as np

sys.path.insert(0, ".")
from theatre_ai.evaluation import actor_disjoint_folds, assert_actor_disjoint
from theatre_ai.fusion import calibrated_probabilities, validation_tuned_fusion


class ResearchInferenceTests(unittest.TestCase):
    def test_actor_disjoint_folds_do_not_leak(self):
        actor_ids = [f"actor-{i // 10}" for i in range(100)]
        folds = actor_disjoint_folds(actor_ids, n_splits=5, seed=3)
        assert_actor_disjoint(folds, actor_ids)
        for fold in folds:
            self.assertTrue(set(fold["test_actors"]).isdisjoint(
                {actor_ids[i] for i in fold["train"]}
            ))

    def test_temperature_calibration_is_not_sharpened(self):
        logits = np.array([[4.0, 0.0], [0.0, 3.0], [3.0, 0.0]])
        labels = np.array([0, 1, 0])
        probabilities, temperature = calibrated_probabilities(logits, labels)
        self.assertGreaterEqual(temperature, 1.0)
        self.assertTrue(np.allclose(probabilities.sum(axis=1), 1.0))

    def test_fusion_can_fall_back_to_audio(self):
        audio = np.array([[0.8, 0.2], [0.1, 0.9], [0.7, 0.3]])
        visual = np.array([[0.1, 0.9], [0.1, 0.9], [0.1, 0.9]])
        labels = np.array([0, 1, 0])
        weight, probabilities = validation_tuned_fusion(audio, visual, labels)
        self.assertGreaterEqual(weight, 0.0)
        self.assertLessEqual(weight, 1.0)
        self.assertEqual(probabilities.shape, (3, 2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
