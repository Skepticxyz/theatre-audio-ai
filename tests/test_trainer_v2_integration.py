import importlib.util
import unittest
from types import SimpleNamespace

from scripts.train_lora_v2 import (
    blocked, inspect_trainer_loader, make_probe, prepared_trainer_inputs,
)
from scripts.validate_training_v2 import CompletionCollator, verify_loader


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

    def test_loader_counts_batches_including_the_partial_batch(self):
        tokenizer = SimpleNamespace(pad_token_id=0, eos_token_id=9)
        self.assertEqual(verify_loader(tokenizer, [self.record] * 3, "right"), 2)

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

    def test_padding_side_and_eos_when_pad_equals_eos(self):
        short = {"input_ids": [6, 9], "attention_mask": [1, 1], "labels": [-100, 9]}
        for side, labels, mask in (("left", [-100, -100, 9], [0, 1, 1]),
                                   ("right", [-100, 9, -100], [1, 1, 0])):
            with self.subTest(side=side):
                batch = CompletionCollator(9, 9, side)([self.record, short])
                self.assertEqual(batch["labels"][1].tolist(), labels)
                self.assertEqual(batch["attention_mask"][1].tolist(), mask)
                inspect_trainer_loader([batch], [self.record, short], 9)

    @unittest.skipUnless(importlib.util.find_spec("peft"), "optional PEFT runtime not installed")
    def test_lora_targets_on_no_forward_probe(self):
        from peft import LoraConfig, get_peft_model

        probe = make_probe(vocab_size=128, pad_id=0, eos_id=9)
        base = list(probe.parameters())
        config = LoraConfig(r=2, lora_alpha=4, target_modules=["q_proj", "v_proj"],
                            task_type="CAUSAL_LM")
        wrapped = get_peft_model(probe, config)
        self.assertTrue(all(not p.requires_grad for p in base))
        trainable = [name for name, p in wrapped.named_parameters() if p.requires_grad]
        self.assertEqual(len(trainable), 4)
        for projection in ("q_proj", "v_proj"):
            for factor in ("lora_A", "lora_B"):
                self.assertTrue(any(f".{projection}.{factor}." in name for name in trainable))
        self.assertTrue(all(p.grad is None and p.device.type == "cpu" for p in wrapped.parameters()))

    def test_family_overlap_rejected_before_tokenization(self):
        with self.assertRaises(ValueError):
            prepared_trainer_inputs(None, {"train": [{"family_group": "x"}],
                                           "validation": [{"family_group": "x"}]})

    def test_training_guard(self):
        with self.assertRaisesRegex(RuntimeError, "TRAINING_DISABLED"):
            blocked()


if __name__ == "__main__":
    unittest.main()
