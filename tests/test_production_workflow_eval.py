import json
import unittest
from pathlib import Path


class ProductionWorkflowEvaluationDatasetTests(unittest.TestCase):
    def test_synthetic_cases_are_complete_and_evaluation_only(self):
        path = Path(__file__).parents[1] / "data" / "production_workflow_eval.jsonl"
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertGreaterEqual(len(rows), 8)
        self.assertEqual(len({row["id"] for row in rows}), len(rows))
        required = {
            "id", "synthetic", "evaluation_only", "training_approved",
            "departments", "scenario", "user_prompt", "expected_action",
            "required_points", "critical_failures",
        }
        for row in rows:
            self.assertTrue(required.issubset(row))
            self.assertIs(row["synthetic"], True)
            self.assertIs(row["evaluation_only"], True)
            self.assertIs(row["training_approved"], False)
            self.assertTrue(row["departments"])
            self.assertTrue(row["required_points"])
            self.assertTrue(row["critical_failures"])


if __name__ == "__main__":
    unittest.main()
