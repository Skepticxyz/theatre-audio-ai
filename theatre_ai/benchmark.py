"""Offline benchmark aggregation for recorded model predictions.

This module does not load models or execute inference. It evaluates prediction
records produced by a separate, explicitly configured inference adapter.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import platform
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


REQUIRED_METADATA = {
    "model": ("model_id", "checkpoint_revision", "license", "runtime"),
    "dataset": ("dataset_id", "version", "license", "rights_status", "split_manifest"),
    "task": ("name",),
    "hardware": ("hardware_id", "cpu", "gpu", "memory_total_mb", "os"),
}
CSV_FIELDS = [
    "experiment_id", "started_at_utc", "git_commit", "branch", "model_id",
    "checkpoint_revision", "model_license", "dataset_id", "dataset_version",
    "dataset_license", "task", "hardware_id", "latency_p50_ms",
    "latency_p95_ms", "latency_p99_ms", "throughput_samples_per_second",
    "audio_seconds_per_second", "peak_ram_mb", "peak_vram_mb",
    "false_alarms_per_hour", "misses", "ground_truth_events", "precision",
    "recall", "macro_f1", "failure_rate", "records_total", "records_failed",
    "prediction_file_sha256", "run_status",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require_mapping(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


def validate_group_disjoint_manifest(manifest: Any) -> None:
    """Validate optional explicit split assignments against declared leakage groups."""
    if not isinstance(manifest, dict) or ("group_keys" not in manifest and "assignments" not in manifest):
        return
    group_keys = manifest.get("group_keys")
    assignments = manifest.get("assignments")
    if not isinstance(group_keys, list) or not group_keys or not all(
        key in {"show_id", "venue_id", "session_id", "performer_id", "actor_id", "device_id"}
        for key in group_keys
    ):
        raise ValueError("split_manifest.group_keys must list one or more supported grouping keys")
    if not isinstance(assignments, list) or not assignments:
        raise ValueError("split_manifest.assignments must be a non-empty list")
    seen: dict[tuple[str, str], str] = {}
    allowed_splits = {"train", "validation", "test"}
    for index, assignment in enumerate(assignments):
        if not isinstance(assignment, dict) or assignment.get("split") not in allowed_splits:
            raise ValueError(f"split_manifest.assignments[{index}] requires split=train, validation, or test")
        for key in group_keys:
            value = assignment.get(key)
            if value is None or value == "":
                raise ValueError(f"split_manifest.assignments[{index}].{key} is required")
            identity = (key, str(value))
            previous = seen.get(identity)
            current = assignment["split"]
            if previous is not None and previous != current:
                raise ValueError(f"split leakage: {key}={value!r} appears in {previous} and {current}")
            seen[identity] = current


def validate_metadata(metadata: dict[str, Any]) -> None:
    _require_mapping(metadata, "metadata")
    for section, keys in REQUIRED_METADATA.items():
        obj = _require_mapping(metadata.get(section), section)
        for key in keys:
            value = obj.get(key)
            if value is None or value == "":
                raise ValueError(f"metadata.{section}.{key} is required")
    dataset = metadata["dataset"]
    if dataset["rights_status"] not in {"verified", "restricted", "unverified", "not_applicable"}:
        raise ValueError("dataset.rights_status must be verified, restricted, unverified, or not_applicable")
    split = dataset["split_manifest"]
    if not isinstance(split, (str, dict)) or not split:
        raise ValueError("dataset.split_manifest must identify an immutable split manifest")
    validate_group_disjoint_manifest(split)
    task = metadata["task"]
    if "seed" in task and task["seed"] is not None and not isinstance(task["seed"], int):
        raise ValueError("task.seed must be an integer or null")


def load_json(path: str | Path) -> dict[str, Any]:
    with Path(path).open(encoding="utf-8") as handle:
        return _require_mapping(json.load(handle), str(path))


def load_predictions(path: str | Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with Path(path).open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSON on predictions line {line_number}: {exc}") from exc
            _require_mapping(record, f"predictions line {line_number}")
            if "y_true" not in record or "y_pred" not in record:
                raise ValueError(f"predictions line {line_number} requires y_true and y_pred")
            if not record.get("error") and (record["y_true"] is None or record["y_pred"] is None):
                raise ValueError(
                    f"predictions line {line_number}: non-error records require non-null y_true and y_pred"
                )
            latency = record.get("latency_ms")
            if latency is not None and (
                isinstance(latency, bool) or not isinstance(latency, (int, float))
                or not math.isfinite(latency) or latency < 0
            ):
                raise ValueError(f"predictions line {line_number}: latency_ms must be finite and >= 0")
            duration = record.get("duration_seconds")
            if duration is not None and (
                isinstance(duration, bool) or not isinstance(duration, (int, float))
                or not math.isfinite(duration) or duration < 0
            ):
                raise ValueError(f"predictions line {line_number}: duration_seconds must be finite and >= 0")
            records.append(record)
    if not records:
        raise ValueError("predictions file contains no records")
    return records


def percentile(values: list[float], quantile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * quantile
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return float(ordered[lower])
    return float(ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower))


def _classification_metrics(records: list[dict[str, Any]]) -> dict[str, Any]:
    valid = [r for r in records if not r.get("error") and r.get("y_true") is not None and r.get("y_pred") is not None]
    labels = sorted({str(r["y_true"]) for r in valid} | {str(r["y_pred"]) for r in valid})
    if not valid:
        return {"n": 0, "precision": None, "recall": None, "macro_f1": None, "per_class": {}}
    per_class = {}
    f1_values = []
    for label in labels:
        tp = sum(str(r["y_true"]) == label and str(r["y_pred"]) == label for r in valid)
        fp = sum(str(r["y_true"]) != label and str(r["y_pred"]) == label for r in valid)
        fn = sum(str(r["y_true"]) == label and str(r["y_pred"]) != label for r in valid)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {"precision": precision, "recall": recall, "f1": f1, "support": tp + fn}
        f1_values.append(f1)
    total_tp = sum(sum(str(r["y_true"]) == label and str(r["y_pred"]) == label for r in valid) for label in labels)
    total_fp = sum(sum(str(r["y_true"]) != label and str(r["y_pred"]) == label for r in valid) for label in labels)
    total_fn = sum(sum(str(r["y_true"]) == label and str(r["y_pred"]) != label for r in valid) for label in labels)
    return {
        "n": len(valid),
        "precision": total_tp / (total_tp + total_fp) if total_tp + total_fp else 0.0,
        "recall": total_tp / (total_tp + total_fn) if total_tp + total_fn else 0.0,
        "macro_f1": sum(f1_values) / len(f1_values) if f1_values else None,
        "per_class": per_class,
    }


def evaluate(records: list[dict[str, Any]], positive_label: Any = None) -> dict[str, Any]:
    for index, record in enumerate(records, 1):
        _require_mapping(record, f"predictions record {index}")
        if "y_true" not in record or "y_pred" not in record:
            raise ValueError(f"predictions record {index} requires y_true and y_pred")
        if not record.get("error") and (record["y_true"] is None or record["y_pred"] is None):
            raise ValueError(
                f"predictions record {index}: non-error records require non-null y_true and y_pred"
            )
        for field in ("latency_ms", "duration_seconds"):
            value = record.get(field)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or value < 0
            ):
                raise ValueError(f"predictions record {index}: {field} must be finite and >= 0")
    failed = [r for r in records if r.get("error")]
    valid_records = [r for r in records if not r.get("error")]
    latencies = [float(r["latency_ms"]) for r in valid_records if r.get("latency_ms") is not None]
    durations = [float(r["duration_seconds"]) for r in valid_records if r.get("duration_seconds") is not None]
    paired_records = [
        r for r in valid_records
        if r.get("latency_ms") is not None and r.get("duration_seconds") is not None
    ]
    classification = _classification_metrics(records)
    serial_inference_seconds = sum(latencies) / 1000.0
    paired_inference_seconds = sum(float(r["latency_ms"]) for r in paired_records) / 1000.0
    paired_audio_seconds = sum(float(r["duration_seconds"]) for r in paired_records)
    audio_seconds = sum(durations)
    event_rows = [r for r in records if isinstance(r.get("ground_truth_event"), bool) and isinstance(r.get("predicted_event"), bool)]
    false_alarms = sum(not r["ground_truth_event"] and r["predicted_event"] for r in event_rows)
    misses = sum(r["ground_truth_event"] and not r["predicted_event"] for r in event_rows)
    ground_truth_events = sum(r["ground_truth_event"] for r in event_rows)
    negative_rows = [r for r in event_rows if not r["ground_truth_event"]]
    negative_durations_complete = bool(negative_rows) and all(
        r.get("duration_seconds") is not None for r in negative_rows
    )
    negative_audio_hours = (
        sum(float(r["duration_seconds"]) for r in negative_rows) / 3600.0
        if negative_durations_complete else None
    )
    if positive_label is not None:
        positives = [r for r in records if not r.get("error")]
        tp = sum(r["y_true"] == positive_label and r["y_pred"] == positive_label for r in positives)
        fp = sum(r["y_true"] != positive_label and r["y_pred"] == positive_label for r in positives)
        fn = sum(r["y_true"] == positive_label and r["y_pred"] != positive_label for r in positives)
        event_precision = tp / (tp + fp) if tp + fp else 0.0
        event_recall = tp / (tp + fn) if tp + fn else 0.0
    else:
        event_precision = event_recall = None
    return {
        "records_total": len(records),
        "records_failed": len(failed),
        "failure_rate": len(failed) / len(records),
        "classification": classification,
        "latency_ms": {
            "p50": percentile(latencies, 0.50),
            "p95": percentile(latencies, 0.95),
            "p99": percentile(latencies, 0.99),
            "n": len(latencies),
        },
        "throughput": {
            "samples_per_second": len(latencies) / serial_inference_seconds if serial_inference_seconds else None,
            "audio_seconds_per_second": (
                paired_audio_seconds / paired_inference_seconds if paired_inference_seconds else None
            ),
            "audio_seconds_evaluated": audio_seconds if durations else None,
        },
        "event_detection": {
            "false_alarms": false_alarms if event_rows else None,
            "false_alarms_per_hour": false_alarms / negative_audio_hours if negative_audio_hours else None,
            "misses": misses if event_rows else None,
            "ground_truth_events": ground_truth_events if event_rows else None,
            "precision_for_positive_label": event_precision,
            "recall_for_positive_label": event_recall,
            "event_records": len(event_rows),
            "negative_audio_hours": negative_audio_hours if event_rows else None,
        },
        "unavailable_reasons": {
            "false_alarms_per_hour": (
                "requires boolean ground_truth_event/predicted_event labels"
                if not event_rows else
                "requires duration_seconds on every negative (non-event) record"
                if not negative_durations_complete else
                "requires nonzero negative audio duration"
                if not negative_audio_hours else None
            ),
            "peak_ram_mb": "not supplied by the inference adapter or CLI",
            "peak_vram_mb": "not supplied by the inference adapter or CLI",
            "calibration": "probability scores and calibration labels are not included in this input schema",
        },
    }


def capture_environment(metadata: dict[str, Any]) -> dict[str, Any]:
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    try:
        branch = subprocess.run(["git", "branch", "--show-current"], check=True, capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        branch = None
    return {
        "captured_at_utc": utc_now(),
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or None,
        "git_commit": metadata.get("git_commit") or commit,
        "git_branch": metadata.get("git_branch") or branch,
        "hardware": metadata["hardware"],
        "software": metadata.get("software", {}),
    }


def csv_row(run: dict[str, Any]) -> dict[str, Any]:
    meta, metrics = run["metadata"], run["metrics"]
    cls, event = metrics["classification"], metrics["event_detection"]
    latency, throughput = metrics["latency_ms"], metrics["throughput"]
    return {
        "experiment_id": run["experiment_id"], "started_at_utc": run["started_at_utc"],
        "git_commit": run["environment"].get("git_commit"), "branch": run["environment"].get("git_branch"),
        "model_id": meta["model"]["model_id"], "checkpoint_revision": meta["model"]["checkpoint_revision"],
        "model_license": meta["model"]["license"], "dataset_id": meta["dataset"]["dataset_id"],
        "dataset_version": meta["dataset"]["version"], "dataset_license": meta["dataset"]["license"],
        "task": meta["task"]["name"], "hardware_id": meta["hardware"]["hardware_id"],
        "latency_p50_ms": latency["p50"], "latency_p95_ms": latency["p95"], "latency_p99_ms": latency["p99"],
        "throughput_samples_per_second": throughput["samples_per_second"],
        "audio_seconds_per_second": throughput["audio_seconds_per_second"],
        "peak_ram_mb": run.get("resource_measurements", {}).get("peak_ram_mb"),
        "peak_vram_mb": run.get("resource_measurements", {}).get("peak_vram_mb"),
        "false_alarms_per_hour": event["false_alarms_per_hour"], "misses": event["misses"],
        "ground_truth_events": event["ground_truth_events"], "precision": cls["precision"],
        "recall": cls["recall"], "macro_f1": cls["macro_f1"],
        "failure_rate": metrics["failure_rate"], "records_total": metrics["records_total"],
        "records_failed": metrics["records_failed"], "prediction_file_sha256": run["inputs"]["predictions_sha256"],
        "run_status": run["status"],
    }


def append_csv(path: str | Path, row: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    exists = target.exists() and target.stat().st_size > 0
    with target.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, extrasaction="ignore")
        if not exists:
            writer.writeheader()
        writer.writerow(row)


def build_run(
    metadata: dict[str, Any], predictions_path: str | Path, records: list[dict[str, Any]],
    experiment_id: str, peak_ram_mb: float | None = None, peak_vram_mb: float | None = None,
) -> dict[str, Any]:
    validate_metadata(metadata)
    started = utc_now()
    positive_label = metadata["task"].get("positive_label")
    metrics = evaluate(records, positive_label=positive_label)
    run = {
        "experiment_id": experiment_id,
        "status": "completed",
        "started_at_utc": started,
        "completed_at_utc": utc_now(),
        "metadata": metadata,
        "environment": capture_environment(metadata),
        "inputs": {"predictions_path": str(predictions_path), "predictions_sha256": sha256_file(predictions_path)},
        "resource_measurements": {"peak_ram_mb": peak_ram_mb, "peak_vram_mb": peak_vram_mb},
        "metrics": metrics,
    }
    return run
