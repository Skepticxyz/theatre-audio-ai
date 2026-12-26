import unittest
from pathlib import Path

from scripts.evaluate_tool_baseline import build_split_assignments, load_examples


ROOT = Path(__file__).resolve().parents[1]


class TrainingSplitTests(unittest.TestCase):
    def test_training_uses_the_baseline_stratified_split(self):
        examples, dataset_sha = load_examples(ROOT / "data/sft_tools.jsonl")
        first = build_split_assignments(examples, dataset_sha, 20261225)
        second = build_split_assignments(examples, dataset_sha, 20261225)
        self.assertEqual(first, second)
        self.assertEqual(set(first), set(range(len(examples))))
        counts = {name: list(first.values()).count(name) for name in ("train", "validation", "test")}
        self.assertEqual(sum(counts.values()), len(examples))
        self.assertGreater(counts["train"], counts["validation"])
        self.assertGreater(counts["validation"], 0)
        self.assertGreater(counts["test"], 0)

    def test_split_is_disjoint_and_complete(self):
        examples, dataset_sha = load_examples(ROOT / "data/sft_tools.jsonl")
        assignments = build_split_assignments(examples, dataset_sha, 20261225)
        partitions = {
            name: {index for index, split in assignments.items() if split == name}
            for name in ("train", "validation", "test")
        }
        self.assertFalse(partitions["train"] & partitions["validation"])
        self.assertFalse(partitions["train"] & partitions["test"])
        self.assertFalse(partitions["validation"] & partitions["test"])
        self.assertEqual(
            partitions["train"] | partitions["validation"] | partitions["test"],
            set(range(len(examples))),
        )


if __name__ == "__main__":
    unittest.main()
