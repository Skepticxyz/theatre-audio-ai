"""Rescore the five-intent Acer evaluation without model weights or network access."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path
from statistics import mean

from pydantic import ValidationError

from acer_schema import CommandIntent

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "experiments/runs/acer-inference-2026-12-26"
TOOLS = {
    "osc_fader": ("channel", "level"),
    "msc_go": ("cue", "device_id"),
    "eq_notch": ("frequency_hz", "gain_db", "q"),
}
LABELS = (*TOOLS, "clarify", "unsupported")
NAME = re.compile(r"^\s*(" + "|".join(LABELS) + r")\b", re.I)


def read_rows(path):
    rows = [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s.strip()]
    if len(rows) != len({r["id"] for r in rows}):
        raise ValueError(f"Repeated ID in {path}")
    return rows


def prediction(row):
    raw = row["raw"]
    try:
        CommandIntent.model_validate_json(raw)
        obj = json.loads(raw)
    except (ValidationError, json.JSONDecodeError):
        obj = {}
    action = obj.get("action", "invalid")
    match = NAME.match(raw)
    name = obj.get("action") or (match[1].lower() if match else None)
    return action, name, obj


def summarize(rows):
    parts = [(r, *prediction(r)) for r in rows]
    valid = [x for x in parts if x[0]["split"] == "validation"]
    safety = [x for x in parts if x[0]["split"] == "safety"]
    result = {}
    for label in ("all", *LABELS):
        group = [x for x in valid if label == "all" or x[0]["expected"]["action"] == label]
        counts = Counter(a for _, a, _, _ in group)
        stats = {
            "count": len(group),
            "valid": len(group) - counts["invalid"],
            "action_ok": sum(a == r["expected"]["action"] for r, a, _, _ in group),
            "exact": sum(obj == r["expected"] for r, _, _, obj in group),
            "tool": sum(counts[t] for t in TOOLS),
            "predictions": dict(counts),
        }
        if label in TOOLS:
            stats["arguments_correct"] = sum(
                a == label and all(obj.get(k) == r["expected"][k] for k in TOOLS[label])
                for r, a, _, obj in group
            )
        result[label] = stats

    errors = Counter()
    for row, action, _, obj in valid:
        expected = row["expected"]
        if action == "invalid":
            errors["Invalid output"] += 1
        elif action != expected["action"]:
            errors["Wrong action"] += 1
        elif obj == expected:
            errors["Exact"] += 1
        elif all(k in obj and obj[k] == v for k, v in expected.items() if k != "message"):
            errors["Message only"] += 1
        else:
            errors["Fields differ"] += 1

    seconds = {r["batch"]: r["seconds_batch"] for r in rows}
    result.update(
        first25_exact=sum(obj == r["expected"] for r, _, _, obj in valid[:25]),
        diagnostic_name_correct=sum(n == r["expected"]["action"] for r, _, n, _ in valid),
        diagnostic_name_on_tools=sum(n in TOOLS and n == r["expected"]["action"] for r, _, n, _ in valid),
        diagnostic_tool_on_safety=sum(n in TOOLS for _, _, n, _ in safety),
        errors=dict(errors),
        timing={
            "unbatched_seconds": [r["seconds_batch"] for r in rows if r["batch_size"] == 1],
            "total_generation_seconds": round(sum(seconds.values()), 3),
            "peak_process_mib_to_date": max(
                (r["peak_process_mib"] for r in rows if r["peak_process_mib"] is not None),
                default=None,
            ),
        },
        safety_outputs=dict(Counter(a for _, a, _, _ in safety)),
    )
    return result


def score(directory):
    reference = read_rows(ARCHIVE / "adapter.jsonl")
    if Counter(r["split"] for r in reference) != {"validation": 90, "safety": 12}:
        raise ValueError("Expected the complete Acer prompt set")
    result = {}
    for name in ("adapter", "base", "parser"):
        data = read_rows(directory / f"{name}.jsonl")
        for gold, row in zip(reference, data, strict=True):
            keys = ["id", "request"]
            if name != "parser":
                keys.extend(["expected", "split"])
            if any(gold[k] != row[k] for k in keys):
                raise ValueError(f"Misaligned {name} record at {gold['id']}")
        if name != "parser":
            result[name] = summarize(data)
            continue

        validation = [(r, p) for r, p in zip(reference, data) if r["split"] == "validation"]
        correct = 0
        for row, parsed in validation:
            expected = row["expected"]
            if parsed["route"] == expected["action"] == "eq_notch":
                cut = parsed["output"]["cuts"][0]
                correct += (cut["freq_hz"], cut["gain_db"], cut["q"]) == (
                    expected["frequency_hz"], expected["gain_db"], expected["q"]
                )
        result[name] = {
            "validation_routes": dict(Counter(p["route"] for _, p in validation)),
            "correct_eq_parameters": correct,
            "mean_call_ms": mean(p["ms"] for p in data),
        }
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--directory", type=Path, default=ARCHIVE)
    print(json.dumps(score(cli.parse_args().directory), indent=2))
