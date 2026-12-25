import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from theatre_ai.benchmark import (
    append_csv, build_run, csv_row, evaluate, load_predictions, validate_group_disjoint_manifest, validate_metadata,
)


METADATA = {
    "model": {"model_id": "example/model", "checkpoint_revision": "abc123", "license": "Apache-2.0", "runtime": "test"},
    "dataset": {"dataset_id": "fixture", "version": "1", "license": "CC0", "rights_status": "verified", "split_manifest": "splits-v1.json"},
    "task": {"name": "binary-event", "positive_label": "event", "seed": 7},
    "hardware": {"hardware_id": "test-host", "cpu": "test-cpu", "gpu": "none", "memory_total_mb": 1024, "os": "test-os"},
}


class BenchmarkTests(unittest.TestCase):
    def test_metadata_requires_provenance_and_split(self):
        validate_metadata(METADATA)
        invalid = json.loads(json.dumps(METADATA))
        invalid["dataset"]["split_manifest"] = ""
        with self.assertRaisesRegex(ValueError, "split_manifest"):
            validate_metadata(invalid)

    def test_split_manifest_rejects_group_leakage(self):
        manifest = {
            "group_keys": ["show_id", "performer_id"],
            "assignments": [
                {"show_id": "show-a", "performer_id": "actor-1", "split": "train"},
                {"show_id": "show-b", "performer_id": "actor-2", "split": "validation"},
                {"show_id": "show-c", "performer_id": "actor-1", "split": "test"},
            ],
        }
        with self.assertRaisesRegex(ValueError, "split leakage"):
            validate_group_disjoint_manifest(manifest)

    def test_classification_latency_and_event_metrics(self):
        records = [
            {"y_true": "event", "y_pred": "event", "latency_ms": 10, "duration_seconds": 60, "ground_truth_event": True, "predicted_event": True},
            {"y_true": "quiet", "y_pred": "event", "latency_ms": 20, "duration_seconds": 3600, "ground_truth_event": False, "predicted_event": True},
            {"y_true": "event", "y_pred": "quiet", "latency_ms": 30, "duration_seconds": 60, "ground_truth_event": True, "predicted_event": False},
            {"y_true": "quiet", "y_pred": "quiet", "latency_ms": 40, "duration_seconds": 3600, "ground_truth_event": False, "predicted_event": False},
        ]
        metrics = evaluate(records, positive_label="event")
        self.assertEqual(metrics["records_total"], 4)
        self.assertEqual(metrics["event_detection"]["false_alarms"], 1)
        self.assertEqual(metrics["event_detection"]["misses"], 1)
        self.assertAlmostEqual(metrics["event_detection"]["false_alarms_per_hour"], 0.5)
        self.assertAlmostEqual(metrics["classification"]["macro_f1"], 0.5)
        self.assertEqual(metrics["latency_ms"]["p50"], 25.0)

    def test_failed_records_remain_in_failure_denominator(self):
        metrics = evaluate([
            {"y_true": "a", "y_pred": "a", "latency_ms": 5},
            {"y_true": None, "y_pred": None, "error": "timeout"},
        ])
        self.assertEqual(metrics["records_failed"], 1)
        self.assertEqual(metrics["failure_rate"], 0.5)
        self.assertEqual(metrics["classification"]["n"], 1)

    def test_jsonl_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "predictions.jsonl"
            path.write_text('{"y_true":"a","y_pred":"a","latency_ms":1}\n', encoding="utf-8")
            self.assertEqual(len(load_predictions(path)), 1)
            path.write_text('{"y_true":"a"}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "y_true and y_pred"):
                load_predictions(path)

    def test_non_error_records_require_non_null_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "predictions.jsonl"
            path.write_text('{"y_true":null,"y_pred":null}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "non-error records require non-null"):
                load_predictions(path)
        with self.assertRaisesRegex(ValueError, "predictions record 1"):
            evaluate([{"y_true": None, "y_pred": "event"}])

    def test_false_alarm_rate_is_unavailable_if_any_negative_duration_is_missing(self):
        records = [
            {"y_true": "event", "y_pred": "event", "latency_ms": 10,
             "duration_seconds": 10, "ground_truth_event": True, "predicted_event": True},
            {"y_true": "quiet", "y_pred": "event", "latency_ms": 10,
             "ground_truth_event": False, "predicted_event": True},
            {"y_true": "quiet", "y_pred": "quiet", "latency_ms": 10,
             "duration_seconds": 3600, "ground_truth_event": False, "predicted_event": False},
        ]
        metrics = evaluate(records)
        self.assertIsNone(metrics["event_detection"]["false_alarms_per_hour"])
        self.assertIn("every negative", metrics["unavailable_reasons"]["false_alarms_per_hour"])

    def test_audio_throughput_uses_only_paired_duration_and_latency_records(self):
        metrics = evaluate([
            {"y_true": "event", "y_pred": "event", "latency_ms": 10},
            {"y_true": "quiet", "y_pred": "quiet", "duration_seconds": 30},
        ])
        self.assertIsNone(metrics["throughput"]["audio_seconds_per_second"])

    def test_evaluate_rejects_invalid_timing_measurements(self):
        for record in (
            {"y_true": "a", "y_pred": "a", "latency_ms": True},
            {"y_true": "a", "y_pred": "a", "duration_seconds": float("nan")},
            {"y_true": "a", "y_pred": "a", "latency_ms": -1},
        ):
            with self.subTest(record=record):
                with self.assertRaisesRegex(ValueError, "must be finite and >= 0"):
                    evaluate([record])

    def test_run_record_and_append_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            predictions = Path(tmp) / "predictions.jsonl"
            predictions.write_text('{"y_true":"ok","y_pred":"ok","latency_ms":2}\n', encoding="utf-8")
            run = build_run(METADATA, predictions, load_predictions(predictions), "unit-test")
            self.assertEqual(run["status"], "completed")
            self.assertEqual(run["inputs"]["predictions_sha256"], hashlib.sha256(predictions.read_bytes()).hexdigest())
            csv_path = Path(tmp) / "results.csv"
            append_csv(csv_path, csv_row(run))
            append_csv(csv_path, csv_row(run))
            self.assertEqual(len(csv_path.read_text().splitlines()), 3)


if __name__ == "__main__":
    unittest.main()
