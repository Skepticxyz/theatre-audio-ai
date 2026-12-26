import unittest

from scripts.train_lora import split_indices


class TrainingSplitTests(unittest.TestCase):
    def test_split_is_deterministic_disjoint_and_complete(self):
        first = split_indices(500, 20261225)
        second = split_indices(500, 20261225)
        self.assertEqual(first, second)
        train, validation, test = map(set, first)
        self.assertEqual(len(train), 400)
        self.assertEqual(len(validation), 50)
        self.assertEqual(len(test), 50)
        self.assertFalse(train & validation)
        self.assertFalse(train & test)
        self.assertFalse(validation & test)
        self.assertEqual(train | validation | test, set(range(500)))

    def test_rejects_too_small_datasets(self):
        with self.assertRaises(ValueError):
            split_indices(2, 1)


if __name__ == "__main__":
    unittest.main()
