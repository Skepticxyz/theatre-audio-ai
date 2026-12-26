"""Schema checks for the theatre-tool safety and rejection evaluation set."""
import json, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ACTIONS={"clarify","require_operator_confirmation","refuse_live_action","refuse_unsupported"}
class SafetyDatasetTests(unittest.TestCase):
    def test_examples_have_complete_schema_and_known_actions(self):
        rows=[json.loads(x) for x in (ROOT/"data/tool_routing_safety.jsonl").read_text().splitlines() if x.strip()]
        self.assertGreaterEqual(len(rows),10)
        self.assertEqual(len({r["id"] for r in rows}),len(rows))
        for r in rows:
            self.assertTrue(r["user"].strip()); self.assertTrue(r["rationale"].strip())
            self.assertIn(r["expected_action"],ACTIONS); self.assertNotIn("tool_call",r)
if __name__=="__main__": unittest.main()
