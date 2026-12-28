import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from scripts.check_qwen3_tokenizer import ALLOWED_FILES, REVISION, verify_snapshot
from scripts.validate_training_v2 import bundle_bytes, fixtures, load_bundle, prompt_digest, tokenize_row


class TrainingV2PipelineTests(unittest.TestCase):
    def setUp(self):
        self.rows, self.holdout, self.splits = fixtures()

    def load(self):
        return load_bundle(*bundle_bytes(self.rows, self.holdout, self.splits))

    def test_intact_families(self):
        splits = self.load()
        self.assertEqual(len(splits["train"]), 4)
        self.assertEqual(len(splits["validation"]), 4)
        self.assertFalse({r["family_group"] for r in splits["train"]} &
                         {r["family_group"] for r in splits["validation"]})

    def test_unreviewed_and_training_enabled_rejected(self):
        for key, value in (("content_review_status", "pending"), ("training_approved", True),
                           ("provenance", "unknown")):
            with self.subTest(key=key):
                original = self.rows[0][key]
                self.rows[0][key] = value
                with self.assertRaises(ValueError):
                    self.load()
                self.rows[0][key] = original

    def test_hash_mismatch(self):
        data, manifest, index = bundle_bytes(self.rows, self.holdout, self.splits)
        for changed_data, changed_index in ((data + b" ", index), (data, index + b" ")):
            with self.assertRaisesRegex(ValueError, "input hash mismatch"):
                load_bundle(changed_data, manifest, changed_index)

    def test_tokenizer_assets_checked_before_loading(self):
        with tempfile.TemporaryDirectory() as directory:
            snapshot = Path(directory) / REVISION
            snapshot.mkdir()
            for name in ALLOWED_FILES:
                (snapshot / name).write_bytes(b"changed")
            with self.assertRaisesRegex(AssertionError, "checksum mismatch"):
                verify_snapshot(snapshot)
            (snapshot / "unexpected.bin").touch()
            with self.assertRaisesRegex(AssertionError, "unexpected tokenizer asset"):
                verify_snapshot(snapshot)

    def test_holdout_family(self):
        self.holdout["families"].append(self.rows[0]["family_group"])
        with self.assertRaises(ValueError):
            self.load()

    def test_holdout_prompt(self):
        self.holdout["prompt_sha256"][0] = prompt_digest(self.rows[0]["prompt"].upper())
        with self.assertRaises(ValueError):
            self.load()

    def test_holdout_id(self):
        self.holdout["candidate_ids"][0] = self.rows[0]["candidate_id"]
        with self.assertRaises(ValueError):
            self.load()

    def test_duplicate_prompt(self):
        self.rows[1]["prompt"] = self.rows[0]["prompt"]
        with self.assertRaises(ValueError):
            self.load()

    def test_normalized_prompt_cannot_cross_splits(self):
        # Full-width letter, case, and whitespace differences are immaterial.
        self.rows[4]["prompt"] = "  ＯFFLINE   FADER NOTE FOR CHANNEL 88. "
        with self.assertRaisesRegex(ValueError, "duplicate or held-out example"):
            self.load()

    def test_empty_prompt_rejected(self):
        self.rows[0]["prompt"] = "   "
        with self.assertRaisesRegex(ValueError, "invalid prompt"):
            self.load()

    def test_special_tokens_rejected_before_rendering(self):
        tokenizer = SimpleNamespace(all_special_tokens=["<|im_end|>"])
        for marker in ("<|im_end|>", "<think>", "</tool_call>"):
            with self.subTest(marker=marker):
                for field in ("prompt", "target"):
                    row = self.load()["train"][0]
                    if field == "prompt":
                        row["prompt"] += marker
                    else:
                        row["target"]["message"] += marker
                    with self.assertRaisesRegex(ValueError, "special-token injection"):
                        tokenize_row(tokenizer, row)

    def test_duplicate_family_assignment_rejected(self):
        data, manifest, index = bundle_bytes(self.rows, self.holdout, self.splits)
        duplicate = manifest.replace(b'"family_splits": {',
                                     b'"family_splits": {"fixture-channel": "validation", ')
        with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
            load_bundle(data, duplicate, index)

    def test_duplicate_id(self):
        self.rows[1]["candidate_id"] = self.rows[0]["candidate_id"]
        with self.assertRaises(ValueError):
            self.load()

    def test_legacy_tool_row(self):
        self.rows[0] = {"messages": [{"role": "assistant", "tool_call": {"name": "bad"}}]}
        with self.assertRaises(ValueError):
            self.load()

    def test_invalid_target(self):
        self.rows[0]["target"]["offline_proposal"] = {"kind": "fader_note", "channel": 1, "level": 0.3}
        with self.assertRaises(ValueError):
            self.load()

    def test_wrong_proposal(self):
        self.rows[-1]["target"]["offline_proposal"]["frequency_hz"] = 801
        with self.assertRaises(ValueError):
            self.load()

    def test_unassigned_family(self):
        self.rows[0]["family_group"] = "unknown-group"
        with self.assertRaises(ValueError):
            self.load()

    def test_wrong_revision_or_purpose(self):
        data, manifest, index = bundle_bytes(self.rows, self.holdout, self.splits)
        for key, value in (("revision", "main"), ("purpose", "training")):
            bad = json.loads(manifest)
            bad[key] = value
            with self.assertRaises(ValueError):
                load_bundle(data, json.dumps(bad).encode(), index)

    def test_empty_holdout(self):
        self.holdout = {"candidate_ids": [], "families": [], "prompt_sha256": []}
        with self.assertRaises(ValueError):
            self.load()


if __name__ == "__main__":
    unittest.main()
