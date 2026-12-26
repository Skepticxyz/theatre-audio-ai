#!/usr/bin/env python3
"""Generate a deterministic, offline baseline for theatre-tool selection.

This is a transparent rules baseline, not a trained model and not audio inference.
It evaluates only the held-out portion of the repository's synthetic SFT examples.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import random
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from theatre_ai import acoustics, msc, osc  # noqa: E402

DATASET_GIT_BLOB_SHA = "9d3925cb985107c6181a905897aaa1bb48723700"  # pragma: allowlist secret (public Git blob SHA for dataset integrity)
SPLIT_SEED = 20261225
SPLIT_RATIOS = {"train": 0.70, "validation": 0.15, "test": 0.15}
SUPPORTED_TOOLS = {"osc_encode", "msc_build", "clamp_eq_proposal"}


def system_memory_mb() -> int | None:
    """Return total physical RAM when the host exposes it."""
    try:
        return int(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / (1024 * 1024))
    except (AttributeError, OSError, ValueError):
        return None


def git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def load_examples(path: Path) -> tuple[list[dict[str, Any]], str]:
    raw = path.read_bytes()
    blob_sha = git_blob_sha1(raw)
    if blob_sha != DATASET_GIT_BLOB_SHA:
        raise ValueError(
            "SFT dataset content changed; review it and deliberately update "
            "DATASET_GIT_BLOB_SHA before generating a new benchmark split."
        )
    examples = []
    for line_number, line in enumerate(raw.decode("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            example = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid dataset JSON on line {line_number}: {exc}") from exc
        messages = example.get("messages", [])
        user = next((m.get("content", "") for m in messages if m.get("role") == "user"), "")
        assistant = next((m for m in messages if m.get("role") == "assistant" and m.get("tool_call")), None)
        tool_output = next((m.get("content", "") for m in messages if m.get("role") == "tool"), None)
        if not user or assistant is None or tool_output is None:
            raise ValueError(f"dataset line {line_number} is missing user/tool-call/tool-output data")
        tool_call = assistant["tool_call"]
        if tool_call.get("name") not in SUPPORTED_TOOLS:
            raise ValueError(f"unsupported tool on dataset line {line_number}: {tool_call.get('name')}")
        examples.append({
            "row_index": len(examples),
            "user_text": user,
            "tool_call": tool_call,
            "tool_output": tool_output,
        })
    if not examples:
        raise ValueError("dataset contains no examples")
    return examples, blob_sha


def build_split_assignments(
    examples: list[dict[str, Any]], dataset_sha: str, seed: int = SPLIT_SEED
) -> dict[int, str]:
    """Create a stable, stratified split; the pinned source hash prevents silent drift."""
    by_tool: dict[str, list[int]] = defaultdict(list)
    for example in examples:
        by_tool[example["tool_call"]["name"]].append(example["row_index"])

    assignments: dict[int, str] = {}
    for tool_name, indexes in sorted(by_tool.items()):
        ordered = sorted(
            indexes,
            key=lambda index: hashlib.sha256(
                f"{dataset_sha}:{seed}:{tool_name}:{index}".encode("utf-8")
            ).hexdigest(),
        )
        train_end = int(len(ordered) * SPLIT_RATIOS["train"])
        validation_end = train_end + int(len(ordered) * SPLIT_RATIOS["validation"])
        for index in ordered[:train_end]:
            assignments[index] = "train"
        for index in ordered[train_end:validation_end]:
            assignments[index] = "validation"
        for index in ordered[validation_end:]:
            assignments[index] = "test"
    return assignments


def parse_user_request(text: str) -> tuple[str, dict[str, Any]] | None:
    """Parse the three explicit synthetic request formats without reading labels."""
    match = re.fullmatch(
        r"Set channel (\d+) fader to ([0-9]+(?:\.[0-9]+)?) \(normalized\)\.",
        text.strip(),
    )
    if match:
        channel, level = match.groups()
        return "osc_encode", {
            "address": f"/ch/{int(channel):02d}/mix/fader",
            "args": [float(level)],
        }

    match = re.fullmatch(
        r"Fire cue ([0-9]+(?:\.[0-9]+)?) on MSC device (\d+)\.",
        text.strip(),
    )
    if match:
        cue, device_id = match.groups()
        return "msc_build", {
            "command": "GO",
            "device_id": int(device_id),
            "cue": cue,
        }

    prefix = "Apply feedback notches:"
    if text.startswith(prefix):
        try:
            cuts = json.loads(text[len(prefix):].strip())
        except json.JSONDecodeError:
            return None
        if isinstance(cuts, list) and all(isinstance(cut, dict) for cut in cuts):
            return "clamp_eq_proposal", {"cuts": cuts}
    return None


def execute_tool(name: str, arguments: dict[str, Any]) -> str:
    if name == "osc_encode":
        return osc.encode(arguments["address"], *arguments.get("args", [])).hex()
    if name == "msc_build":
        return msc.build(
            arguments["command"],
            device_id=arguments.get("device_id", 0x7F),
            command_format=arguments.get("command_format", 0x7F),
            cue=arguments.get("cue"),
            cue_list=arguments.get("cue_list"),
        ).hex(" ")
    if name == "clamp_eq_proposal":
        return json.dumps(acoustics.clamp_eq_proposal(arguments["cuts"]))
    raise ValueError(f"unsupported baseline tool: {name}")


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def normalize_output(tool_name: str, value: str) -> str:
    if tool_name in {"osc_encode", "msc_build"}:
        return value.replace(" ", "").lower()
    try:
        return canonical_json(json.loads(value))
    except json.JSONDecodeError:
        return value


def predict_example(example: dict[str, Any]) -> tuple[dict[str, Any], float]:
    started = time.perf_counter()
    parsed = parse_user_request(example["user_text"])
    if parsed is None:
        predicted_tool, predicted_args, predicted_output = "unrecognized", None, None
    else:
        predicted_tool, predicted_args = parsed
        predicted_output = execute_tool(predicted_tool, predicted_args)
    latency_ms = (time.perf_counter() - started) * 1000.0

    gold = example["tool_call"]
    same_tool = predicted_tool == gold["name"]
    arguments_match = same_tool and canonical_json(predicted_args) == canonical_json(gold["arguments"])
    output_match = (
        same_tool
        and normalize_output(predicted_tool, predicted_output)
        == normalize_output(gold["name"], example["tool_output"])
    )
    return {
        "y_true": gold["name"],
        "y_pred": predicted_tool,
        "latency_ms": latency_ms,
        "tool_arguments_exact_match": arguments_match,
        "tool_output_exact_match": output_match,
    }, latency_ms


def write_new(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    path.write_text(content, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/sft_tools.jsonl")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=SPLIT_SEED)
    args = parser.parse_args()

    try:
        examples, dataset_sha = load_examples(args.dataset)
        assignments = build_split_assignments(examples, dataset_sha, args.seed)
        test_examples = [row for row in examples if assignments[row["row_index"]] == "test"]
        predictions = []
        for example in test_examples:
            prediction, _ = predict_example(example)
            predictions.append(prediction)

        if not predictions:
            raise ValueError("test split is empty")

        total = len(predictions)
        counts = Counter(row["y_true"] for row in predictions)
        summary = {
            "baseline_type": "deterministic-rule-based",
            "baseline_version": "1",
            "warning": (
                "This measures a hand-written parser against synthetic prompt templates. "
                "It is not trained-model performance, real-world generalization, or audio recognition."
            ),
            "records_total": total,
            "tool_selection_accuracy": sum(r["y_true"] == r["y_pred"] for r in predictions) / total,
            "tool_arguments_exact_match_rate": sum(r["tool_arguments_exact_match"] for r in predictions) / total,
            "tool_output_exact_match_rate": sum(r["tool_output_exact_match"] for r in predictions) / total,
            "per_tool_test_counts": dict(sorted(counts.items())),
            "parse_failures": sum(r["y_pred"] == "unrecognized" for r in predictions),
            "latency_scope": "rule parsing and deterministic tool execution only; not model inference",
        }

        split_manifest = {
            "manifest_version": "tool-use-v1",
            "dataset_path": str(args.dataset),
            "dataset_git_blob_sha1": dataset_sha,
            "seed": args.seed,
            "ratios": SPLIT_RATIOS,
            "row_count": len(examples),
            "assignments": [
                {"row_index": row["row_index"], "tool": row["tool_call"]["name"], "split": assignments[row["row_index"]]}
                for row in examples
            ],
        }

        commit = os.environ.get("GITHUB_SHA", "local-uncommitted")
        metadata = {
            "model": {
                "model_id": "deterministic-theatre-tool-rule-baseline",
                "checkpoint_revision": commit,
                "license": "not-applicable-no-model-weights",
                "runtime": "python-rule-parser-and-project-tool-functions",
            },
            "dataset": {
                "dataset_id": "repository-synthetic-sft-tool-examples",
                "version": dataset_sha,
                "license": "repository-synthetic-data; rights review pending",
                "rights_status": "unverified",
                "split_manifest": "split-manifest.json",
            },
            "task": {
                "name": "theatre-tool-selection",
                "seed": args.seed,
                "positive_label": None,
            },
            "hardware": {
                "hardware_id": os.environ.get("RUNNER_NAME", "local-runner"),
                "cpu": platform.processor() or platform.machine(),
                "gpu": "none",
                "memory_total_mb": system_memory_mb(),
                "os": platform.platform(),
            },
            "git_commit": commit,
            "git_branch": os.environ.get("GITHUB_REF_NAME", "local"),
            "software": {"python": platform.python_version(), "frameworks": {}},
        }

        output = args.output_dir
        write_new(output / "predictions.jsonl", "".join(canonical_json(row) + "\n" for row in predictions))
        write_new(output / "split-manifest.json", json.dumps(split_manifest, indent=2, sort_keys=True) + "\n")
        write_new(output / "metadata.json", json.dumps(metadata, indent=2, sort_keys=True) + "\n")
        write_new(output / "baseline-metrics.json", json.dumps(summary, indent=2, sort_keys=True) + "\n")
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"tool baseline error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
