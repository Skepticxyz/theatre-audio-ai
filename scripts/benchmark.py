#!/usr/bin/env python3
"""CLI for offline evaluation of model prediction JSONL files."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Allow direct execution as `python scripts/benchmark.py` from any working directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from theatre_ai.benchmark import (
    append_csv, build_run, csv_row, load_json, load_predictions, validate_metadata,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", required=True, help="JSON run metadata file")
    parser.add_argument("--predictions", required=True, help="JSONL file of recorded predictions")
    parser.add_argument("--output-dir", default="experiments/runs", help="directory for run JSON records")
    parser.add_argument("--summary-csv", default="experiments/benchmark-results.csv", help="append-only CSV summary")
    parser.add_argument("--experiment-id", help="unique run identifier (default: UTC timestamp)")
    parser.add_argument("--peak-ram-mb", type=float, help="measured peak RAM in MB, captured externally")
    parser.add_argument("--peak-vram-mb", type=float, help="measured peak GPU/unified memory in MB, captured externally")
    parser.add_argument("--dry-run", action="store_true", help="validate and calculate, but write no files")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        metadata = load_json(args.metadata)
        validate_metadata(metadata)
        records = load_predictions(args.predictions)
        experiment_id = args.experiment_id or __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).strftime("run-%Y%m%dT%H%M%SZ")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", experiment_id):
            raise ValueError("experiment-id may contain only letters, digits, dot, underscore, and hyphen")
        for label, value in (("peak-ram-mb", args.peak_ram_mb), ("peak-vram-mb", args.peak_vram_mb)):
            if value is not None and value < 0:
                raise ValueError(f"{label} must be >= 0")
        run = build_run(metadata, args.predictions, records, experiment_id, args.peak_ram_mb, args.peak_vram_mb)
        print(json.dumps({"experiment_id": experiment_id, "records": len(records), "metrics": run["metrics"]}, indent=2))
        if args.dry_run:
            print("DRY RUN: no output files were written.")
            return 0
        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        run_path = output_dir / f"{experiment_id}.json"
        if run_path.exists():
            raise FileExistsError(f"run record already exists: {run_path}")
        run_path.write_text(json.dumps(run, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        append_csv(args.summary_csv, csv_row(run))
        print(f"Wrote {run_path} and appended {args.summary_csv}")
        return 0
    except (OSError, ValueError, TypeError) as exc:
        print(f"benchmark error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
