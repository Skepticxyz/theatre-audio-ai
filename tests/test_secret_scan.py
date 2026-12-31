import hashlib
import json
import unittest
from pathlib import Path

from scripts.check_secret_scan import verified_fixture
from theatre_ai import osc


class TestSecretScan(unittest.TestCase):
    def test_specific_fixture_can_be_reproduced(self):
        lines = Path("data/sft_tools.jsonl").read_text().splitlines()
        for number, line in enumerate(lines, 1):
            row = json.loads(line)
            call = row["messages"][1]["tool_call"]
            if call["name"] != "osc_encode":
                continue
            args = call["arguments"]
            frame = osc.encode(args["address"], *args["args"]).hex()
            item = {"type": "Hex High Entropy String", "line_number": number,
                    "hashed_secret": hashlib.sha1(frame.encode()).hexdigest()}
            self.assertTrue(verified_fixture("data/sft_tools.jsonl", item))
            self.assertFalse(verified_fixture("data/sft_tools.jsonl", {**item, "hashed_secret": "0" * 40}))
            self.assertFalse(verified_fixture("data/sft_tools.jsonl", {**item, "type": "Other Secret"}))
            break
        else:
            self.fail("No OSC fixture found")

    def test_unrelated_path_never_exempted(self):
        self.assertFalse(verified_fixture("README.md", {
            "type": "Hex High Entropy String", "line_number": 1, "hashed_secret": "0" * 40
        }))
