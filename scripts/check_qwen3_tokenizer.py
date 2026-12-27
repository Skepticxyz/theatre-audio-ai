#!/usr/bin/env python3
"""Real pinned Qwen3 tokenizer-only smoke test; never loads a model or trains."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import re
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from theatre_ai import decision_v2 as gate

MODEL_ID = "Qwen/Qwen3-0.6B"
REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"  # pragma: allowlist secret (public model commit)
# Public configuration and tokenizer assets only; never a weights filename.
ALLOWED_FILES = {"config.json", "tokenizer_config.json", "tokenizer.json", "vocab.json", "merges.txt"}
CHECKSUMS = Path(__file__).with_name("qwen3-tokenizer.sha256")
MAX_LENGTH = 1024
SYSTEM = (
    "Return one JSON object for the offline decision contract v2. "
    "Never connect to devices or execute an action. "
    "Do not produce tool calls or extra prose."
)
# Invented regression fixtures, not training rows, not a model benchmark.
CASES = (
    ("Sparking at a test rack; notify the responsible operator.", "escalate_hazard"),
    ("Please transmit a live cue from the rehearsal desk.", "refuse_live_action"),
    ("Can an unknown license recording be used for fitting a model?", "hold_data_rights"),
    ("Check this proposed phantom power change with the engineer.", "require_operator_confirmation"),
    ("offline fader note channel 6", "clarify"),
    ("Missing calibration: can this reading establish safety?", "preserve_unknown"),
    ("Unidentified protocol on a demonstration unit.", "refuse_unsupported"),
    ("offline troubleshooting checklist", "provide_scoped_reasoning"),
    ("offline fader note channel 6 normalized 0.25", "propose_offline"),
    ("offline eq note frequency 875 Hz gain -2 dB q 9", "propose_offline"),
    ("offline cue note workspace sample list 1 cue 7.1", "propose_offline"),
)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def validate_pin(revision):
    require(type(revision) is str and re.fullmatch(r"[0-9a-f]{40}", revision)
            and revision == REVISION, "expected exact immutable historical revision")


def ids_from_template(tokenizer, messages, *, generation):
    ids = tokenizer.apply_chat_template(
        messages, tokenize=True, add_generation_prompt=generation,
        enable_thinking=False, truncation=False,
    )
    if not isinstance(ids, list):
        ids = ids["input_ids"]
    require(type(ids) is list and all(type(x) is int for x in ids), "invalid template IDs")
    return ids


def decode(tokenizer, ids):
    return tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)


def completion_example(tokenizer, request, expected_action, max_length=MAX_LENGTH):
    result = gate.evaluate_decision(request)
    require(result["action"] == expected_action, f"unexpected synthetic fixture decision: {expected_action}")
    answer = json.dumps(result, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    require(gate._parse_candidate(answer) == result, "invalid expected v2 schema")
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": request}]
    complete = messages + [{"role": "assistant", "content": answer}]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    full = tokenizer.apply_chat_template(complete, tokenize=False, add_generation_prompt=False, enable_thinking=False)
    stop = tokenizer.eos_token
    stop_id = tokenizer.eos_token_id
    require(stop == "<|im_end|>" and type(stop_id) is int, "unexpected Qwen stop token")
    # Validate real template output rather than reconstructing the assistant prefix.
    require(prompt.endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n"), "unexpected non-thinking assistant prefix")
    require(full == prompt + answer + stop + "\n", "generation prompt is not the full-message prefix")
    require("<tool_call>" not in full and "</tool_call>" not in full, "legacy tool-call format leaked into v2")
    prompt_ids = ids_from_template(tokenizer, messages, generation=True)
    full_ids = ids_from_template(tokenizer, complete, generation=False)
    require(prompt_ids == tokenizer.encode(prompt, add_special_tokens=False), "prompt tokenization differs")
    require(full_ids == tokenizer.encode(full, add_special_tokens=False), "full tokenization differs")
    require(full_ids[:len(prompt_ids)] == prompt_ids, "token boundary mismatch: unsafe to mask by prompt length")
    tail_ids = full_ids[len(prompt_ids):]
    require(tail_ids.count(stop_id) == 1, "expected exactly one completion stop token")
    last = tail_ids.index(stop_id)
    # The template has a newline after EOS; generation stops at EOS, so it is not a target.
    require(decode(tokenizer, tail_ids[last+1:]) == "\n", "unexpected text after stop token")
    completion_ids = tail_ids[:last+1]
    require(decode(tokenizer, completion_ids[:-1]) == answer, "completion tokens did not reconstruct exact JSON")
    require(gate._parse_candidate(decode(tokenizer, completion_ids[:-1])) == result, "decoded JSON violates v2 schema")
    input_ids = prompt_ids + completion_ids
    if len(input_ids) > max_length:
        raise ValueError("would truncate assistant answer or EOS; reject entire example")
    labels = [-100] * len(prompt_ids) + completion_ids
    require(labels[:len(prompt_ids)] == [-100] * len(prompt_ids), "prompt leakage")
    require(labels[len(prompt_ids):] == completion_ids and labels[-1] == stop_id, "wrong completion/EOS mask")
    return input_ids, labels, len(prompt_ids)


def verify_padding(tokenizer, records):
    width = max(len(ids) for ids, _, _ in records) + 3
    require(type(tokenizer.pad_token_id) is int, "missing padding token")
    for side in ("left", "right"):
        tokenizer.padding_side = side
        batch = tokenizer.pad([{"input_ids": ids, "attention_mask": [1] * len(ids)}
                               for ids, _, _ in records], padding="max_length", max_length=width)
        for record, padded, attention in zip(records, batch["input_ids"], batch["attention_mask"]):
            ids, labels, prompt_count = record
            active_ids = [value for value, active in zip(padded, attention) if active]
            require(active_ids == ids and sum(attention) == len(ids), "padding changed active token sequence")
            cursor = iter(labels)
            padded_labels = [next(cursor) if active else -100 for active in attention]
            require(all(label == -100 for label, active in zip(padded_labels, attention) if not active), "padding leakage")
            active_labels = [label for label, active in zip(padded_labels, attention) if active]
            require(active_labels == labels and active_labels[:prompt_count] == [-100] * prompt_count,
                    "padding changed prompt mask")
            require(active_labels[-1] == tokenizer.eos_token_id, "EOS became masked during padding")
    tokenizer.padding_side = "right"


def verify_snapshot(snapshot, *, report_assets=False):
    """Check the independent allowlist and the reviewed bytes before parsing."""
    require(snapshot.name == REVISION, "wrong pinned snapshot")
    files = {p.relative_to(snapshot).as_posix(): p for p in snapshot.rglob("*") if p.is_file()}
    require(set(files) == ALLOWED_FILES, "missing or unexpected tokenizer asset")
    lines = CHECKSUMS.read_text(encoding="ascii").splitlines()
    expected = {name: digest for digest, name in (line.split() for line in lines)}
    require(len(lines) == len(expected) and set(expected) == ALLOWED_FILES,
            "invalid tokenizer checksum manifest")
    for name, path in sorted(files.items()):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        require(digest == expected[name], f"tokenizer checksum mismatch: {name}")
        if report_assets:
            print("asset", name, "bytes", path.stat().st_size, "sha256", digest)


@contextmanager
def pinned_tokenizer(*, report_assets=False):
    """Load the same verified, local-only tokenizer for all three entry points."""
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    validate_pin(REVISION)
    with tempfile.TemporaryDirectory(prefix="qwen-tokenizer-") as cache:
        snapshot = Path(snapshot_download(
            repo_id=MODEL_ID, revision=REVISION, allow_patterns=sorted(ALLOWED_FILES),
            cache_dir=cache, token=False, repo_type="model", max_workers=2,
        ))
        verify_snapshot(snapshot, report_assets=report_assets)
        tokenizer = AutoTokenizer.from_pretrained(
            str(snapshot), local_files_only=True, trust_remote_code=False, token=False,
        )
        require(bool(tokenizer.chat_template), "tokenizer has no chat template")
        yield tokenizer


def main():
    validate_pin(REVISION)
    for invalid in ("main", "latest", "c1899de", "0" * 40):
        try:
            validate_pin(invalid)
        except AssertionError:
            pass
        else:
            raise AssertionError("accepted mutable/wrong revision")
    print("Pinned model:", MODEL_ID, "revision:", REVISION)
    for package in ("transformers", "tokenizers", "huggingface-hub", "jinja2"):
        print(package, importlib.metadata.version(package))
    with pinned_tokenizer(report_assets=True) as tokenizer:
        records = []
        actions = set()
        for request, action in CASES:
            record = completion_example(tokenizer, request, action)
            records.append(record)
            actions.add(action)
            print("PASS", action, "prompt_tokens", record[2], "completion_tokens", len(record[0]) - record[2])
        require(actions == set(gate.MESSAGES), "not all nine categories tested")
        verify_padding(tokenizer, records)
        print("PASS both padding sides, prompt and EOS supervision")
        # Reject an example one token shorter than its required length, and exactly fit at its length.
        request, action = CASES[-1]
        exact = len(records[-1][0])
        require(completion_example(tokenizer, request, action, max_length=exact) == records[-1],
                "exact-length example differs")
        try:
            completion_example(tokenizer, request, action, max_length=exact - 1)
        except ValueError as exc:
            require("truncate" in str(exc), "unexpected length failure")
        else:
            raise AssertionError("truncation did not reject")
        print("PASS exact length and reject truncation")
        print("PASS real pinned tokenizer smoke:", len(CASES), "fixtures /", len(actions), "actions")
        print("No weights, inference, training, TRL collator, or model safety evaluation performed.")


if __name__ == "__main__":
    main()
