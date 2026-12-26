import json
import tempfile
import unittest
from pathlib import Path

from scripts.evaluate_tool_baseline import (
    build_split_assignments,
    normalize_output,
    parse_user_request,
    predict_example,
)


class ToolBaselineTests(unittest.TestCase):
    def test_parses_osc_fader_request(self):
        name, arguments = parse_user_request("Set channel 7 fader to 0.375 (normalized).")
        self.assertEqual(name, "osc_encode")
        self.assertEqual(arguments, {
            "address": "/ch/07/mix/fader",
            "args": [0.375],
        })

    def test_parses_msc_cue_request(self):
        name, arguments = parse_user_request("Fire cue 20.5 on MSC device 12.")
        self.assertEqual(name, "msc_build")
        self.assertEqual(arguments, {
            "command": "GO",
            "device_id": 12,
            "cue": "20.5",
        })

    def test_parses_eq_json_request(self):
        name, arguments = parse_user_request(
            'Apply feedback notches: [{"freq_hz": 1000, "gain_db": -12, "q": 8}]'
        )
        self.assertEqual(name, "clamp_eq_proposal")
        self.assertEqual(arguments["cuts"][0]["freq_hz"], 1000)

    def test_unknown_or_malformed_request_is_not_guessed(self):
        self.assertIsNone(parse_user_request("Set the stage lights to blue."))
        self.assertIsNone(parse_user_request("Apply feedback notches: not-json"))

    def test_split_is_deterministic_stratified_and_complete(self):
        examples = [
            {"row_index": i, "tool_call": {"name": "osc_encode" if i < 20 else "msc_build"}}
            for i in range(40)
        ]
        first = build_split_assignments(examples, "fixed-dataset-hash", seed=9)
        second = build_split_assignments(examples, "fixed-dataset-hash", seed=9)
        self.assertEqual(first, second)
        self.assertEqual(set(first), set(range(40)))
        for tool in ("osc_encode", "msc_build"):
            splits = [first[row["row_index"]] for row in examples if row["tool_call"]["name"] == tool]
            self.assertEqual(splits.count("train"), 14)
            self.assertEqual(splits.count("validation"), 3)
            self.assertEqual(splits.count("test"), 3)

    def test_prediction_records_tool_and_argument_correctness(self):
        example = {
            "user_text": "Set channel 27 fader to 0.04 (normalized).",
            "tool_call": {
                "name": "osc_encode",
                "arguments": {"address": "/ch/27/mix/fader", "args": [0.04]},
            },
            "tool_output": "2f63682f32372f6d69782f6661646572000000002c6600003d23d70a",  # pragma: allowlist secret (synthetic OSC frame fixture)
        }
        prediction, latency = predict_example(example)
        self.assertEqual(prediction["y_true"], "osc_encode")
        self.assertEqual(prediction["y_pred"], "osc_encode")
        self.assertTrue(prediction["tool_arguments_exact_match"])
        self.assertTrue(prediction["tool_output_exact_match"])
        self.assertGreaterEqual(latency, 0)
        self.assertEqual(prediction["latency_ms"], latency)

    def test_msc_output_normalization_ignores_hex_spacing(self):
        self.assertEqual(
            normalize_output("msc_build", "f0 7f 0c 02 7f 01 32 30 f7"),
            normalize_output("msc_build", "f07f0c027f013230f7"),
        )


if __name__ == "__main__":
    unittest.main()
