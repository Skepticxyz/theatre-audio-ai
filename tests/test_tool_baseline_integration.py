"""End-to-end smoke test for the offline theatre-tool baseline pipeline."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ToolBaselineIntegrationTests(unittest.TestCase):
    def test_generator_output_runs_through_benchmark_cli(self):
        with tempfile.TemporaryDirectory(prefix="theatre-tool-baseline-") as temp:
            work = Path(temp)
            baseline_dir = work / "baseline"
            benchmark_dir = work / "benchmark-runs"
            summary_csv = work / "benchmark-results.csv"

            env = os.environ.copy()
            env["PYTHONHASHSEED"] = "0"
            generated = subprocess.run(
                [
                    sys.executable,
                    "scripts/evaluate_tool_baseline.py",
                    "--dataset",
                    "data/sft_tools.jsonl",
                    "--output-dir",
                    str(baseline_dir),
                ],
                cwd=ROOT,
                env=env,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(
                generated.returncode,
                0,
                msg=f"baseline generator failed:\n{generated.stdout}\n{generated.stderr}",
            )

            expected_files = {
                "predictions.jsonl",
                "split-manifest.json",
                "metadata.json",
                "baseline-metrics.json",
            }
            self.assertTrue(expected_files.issubset({p.name for p in baseline_dir.iterdir()}))

            manifest = json.loads((baseline_dir / "split-manifest.json").read_text())
            expected_test_count = sum(
                row["split"] == "test" for row in manifest["assignments"]
            )
            prediction_lines = [
                line
                for line in (baseline_dir / "predictions.jsonl").read_text().splitlines()
                if line.strip()
            ]
            self.assertGreater(expected_test_count, 0)
            self.assertEqual(len(prediction_lines), expected_test_count)

            baseline_metrics = json.loads(
                (baseline_dir / "baseline-metrics.json").read_text()
            )
            self.assertEqual(baseline_metrics["records_total"], expected_test_count)

            benchmarked = subprocess.run(
                [
                    sys.executable,
                    "scripts/benchmark.py",
                    "--metadata",
                    str(baseline_dir / "metadata.json"),
                    "--predictions",
                    str(baseline_dir / "predictions.jsonl"),
                    "--output-dir",
                    str(benchmark_dir),
                    "--summary-csv",
                    str(summary_csv),
                    "--experiment-id",
                    "integration-smoke",
                ],
                cwd=ROOT,
                env=env,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(
                benchmarked.returncode,
                0,
                msg=f"benchmark CLI failed:\n{benchmarked.stdout}\n{benchmarked.stderr}",
            )

            run_record = benchmark_dir / "integration-smoke.json"
            self.assertTrue(run_record.is_file())
            self.assertTrue(summary_csv.is_file())
            run = json.loads(run_record.read_text())
            self.assertEqual(run["metrics"]["records_total"], expected_test_count)
            self.assertEqual(run["metrics"]["records_failed"], 0)
            self.assertEqual(
                run["metrics"]["classification"]["n"], expected_test_count
            )
            self.assertIn("macro_f1", run["metrics"]["classification"])


if __name__ == "__main__":
    unittest.main()
