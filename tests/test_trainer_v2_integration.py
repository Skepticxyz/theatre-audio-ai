import unittest

from scripts.train_lora_v2 import (
    blocked, inspect_trainer_loader, prepared_trainer_inputs,
)


class TrainerV2IntegrationTests(unittest.TestCase):
    def setUp(self):
        try:
            import torch
        except ImportError:
            self.skipTest("optional CPU torch runtime not installed")
        self.torch = torch
        self.record = {"input_ids": [7, 8, 9], "attention_mask": [1, 1, 1],
                       "labels": [-100, 8, 9]}

    def batch(self, ids=(7, 8, 9, 0), mask=(1, 1, 1, 0), labels=(-100, 8, 9, -100)):
        return {"input_ids": self.torch.tensor([ids]), "attention_mask": self.torch.tensor([mask]),
                "labels": self.torch.tensor([labels])}

    def test_exact_membership_and_labels(self):
        self.assertEqual(inspect_trainer_loader([self.batch()], [self.record], 9),
                         {"examples": 1, "batches": 1})

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            inspect_trainer_loader([self.batch(), self.batch()], [self.record], 9)

    def test_dropped_row_rejected(self):
        with self.assertRaises(ValueError):
            inspect_trainer_loader([], [self.record], 9)

    def test_prompt_leak_rejected(self):
        with self.assertRaises(ValueError):
            inspect_trainer_loader([self.batch(labels=(7, 8, 9, -100))], [self.record], 9)

    def test_padding_leak_rejected(self):
        with self.assertRaises(ValueError):
            inspect_trainer_loader([self.batch(labels=(-100, 8, 9, 0))], [self.record], 9)

    def test_missing_eos_rejected(self):
        with self.assertRaises(ValueError):
            inspect_trainer_loader([self.batch(labels=(-100, 8, -100, -100))], [self.record], 9)

    def test_family_overlap_rejected_before_tokenization(self):
        with self.assertRaises(ValueError):
            prepared_trainer_inputs(None, {"train": [{"family_group": "x"}],
                                           "validation": [{"family_group": "x"}]})

    def test_training_guard(self):
        with self.assertRaisesRegex(RuntimeError, "TRAINING_DISABLED"):
            blocked()


if __name__ == "__main__":
    unittest.main()
