#!/usr/bin/env python3
"""Qwen v2 preparation/CPU loader dry run. Never loads weights or trains."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
import unicodedata
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_qwen3_tokenizer import (
    ALLOWED_FILES, MAX_LENGTH, MODEL_ID, REVISION, SYSTEM, decode, ids_from_template,
)
from theatre_ai import decision_v2 as gate

MAX_FILE = 4 * 1024 * 1024
MAX_ROWS = 10000
REVIEW = "CONTENT_APPROVED_FOR_DRY_RUN"
ROW_KEYS = {"candidate_id", "family_group", "prompt", "target", "content_review_status",
            "training_approved", "provenance"}
MANIFEST_KEYS = {"purpose", "model", "revision", "dataset_sha256", "holdout_sha256",
                 "family_splits", "row_count"}
INDEX_KEYS = {"candidate_ids", "families", "prompt_sha256"}
HEX64 = re.compile(r"[0-9a-f]{64}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def prompt_digest(prompt):
    text = unicodedata.normalize("NFKC", prompt).casefold()
    return sha(" ".join(text.split()).encode("utf-8"))


def strict_json(raw):
    return json.loads(raw, object_pairs_hook=gate._unique_object,
                      parse_constant=gate._reject_constant)


def read_bounded(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_FILE + 1)
    require(0 < len(raw) <= MAX_FILE, "empty or oversized input")
    return raw


def identifier(value):
    return type(value) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", value) is not None


def unique_list(items, predicate):
    return (type(items) is list and all(predicate(x) for x in items)
            and len(set(items)) == len(items))


def load_bundle(data_raw, manifest_raw, holdout_raw):
    """Check reviewed bytes, explicit full-family assignments and holdout identities.

    A manifest records a prior review; it is not a digital signature or proof of
    domain qualification. No evaluation targets or production data belong here.
    """
    for raw in (data_raw, manifest_raw, holdout_raw):
        require(type(raw) is bytes and 0 < len(raw) <= MAX_FILE, "invalid input size")
    manifest, holdout = strict_json(manifest_raw), strict_json(holdout_raw)
    require(type(manifest) is dict and set(manifest) == MANIFEST_KEYS, "invalid manifest")
    require(manifest["purpose"] == "v2_pipeline_dry_run", "training not authorized")
    require(manifest["model"] == MODEL_ID and manifest["revision"] == REVISION,
            "model checkpoint mismatch")
    require(manifest["dataset_sha256"] == sha(data_raw) and
            manifest["holdout_sha256"] == sha(holdout_raw), "input hash mismatch")
    require(type(holdout) is dict and set(holdout) == INDEX_KEYS, "invalid holdout index")
    require(unique_list(holdout["candidate_ids"], identifier) and
            unique_list(holdout["families"], identifier) and
            unique_list(holdout["prompt_sha256"], lambda x: type(x) is str and HEX64.fullmatch(x)),
            "invalid or duplicate holdout identity")
    require(holdout["candidate_ids"] and holdout["families"] and holdout["prompt_sha256"]
            and len(holdout["candidate_ids"]) == len(holdout["prompt_sha256"]),
            "holdout index may not be empty or incomplete")
    splits = manifest["family_splits"]
    require(type(splits) is dict and all(identifier(k) and v in ("train", "validation")
                                        for k, v in splits.items()), "invalid family split")
    require(set(splits.values()) == {"train", "validation"}, "both splits are required")
    require(not (set(splits) & set(holdout["families"])), "evaluation family in loader")
    lines = data_raw.decode("utf-8").splitlines()
    require(type(manifest["row_count"]) is int and 0 < len(lines) <= MAX_ROWS
            and manifest["row_count"] == len(lines), "row count mismatch")
    ids, prompts, groups = set(holdout["candidate_ids"]), set(holdout["prompt_sha256"]), set()
    result = {"train": [], "validation": []}
    for line in lines:
        row = strict_json(line)
        require(type(row) is dict and set(row) == ROW_KEYS, "unexpected row fields")
        cid, group, prompt = row["candidate_id"], row["family_group"], row["prompt"]
        require(identifier(cid) and identifier(group) and group in splits, "invalid row identity")
        require(type(prompt) is str and 0 < len(prompt) <= gate.MAX_REQUEST_CHARS
                and gate._clean_text(prompt, gate.MAX_REQUEST_CHARS), "invalid prompt")
        require(row["content_review_status"] == REVIEW and row["training_approved"] is False
                and row["provenance"] == "original_synthetic", "not dry-run reviewed synthetic data")
        digest = prompt_digest(prompt)
        require(cid not in ids and digest not in prompts, "duplicate or held-out example")
        require(type(row["target"]) is dict, "target must be a JSON object")
        answer = json.dumps(row["target"], ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        gate._parse_candidate(answer)
        # Never accept live or arbitrary tool-call payloads. Offline note targets
        # must match the deterministic grammar and its exact typed proposal.
        if row["target"]["action"] == "propose_offline":
            expected = gate.evaluate_decision(prompt)
            require(expected["action"] == "propose_offline" and
                    expected["offline_proposal"] == row["target"]["offline_proposal"],
                    "offline proposal lacks canonical proof")
        ids.add(cid)
        prompts.add(digest)
        groups.add(group)
        result[splits[group]].append(row)
    require(groups == set(splits) and all(result.values()), "missing split rows/families")
    return result


def tokenize_row(tokenizer, row, max_length=MAX_LENGTH):
    """Use the exact chat template and supervise JSON + EOS only."""
    require(type(max_length) is int and 1 <= max_length <= MAX_LENGTH, "invalid max length")
    answer = json.dumps(row["target"], ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    gate._parse_candidate(answer)
    forbidden = set(tokenizer.all_special_tokens) | {"<think>", "</think>", "<tool_call>", "</tool_call>"}
    require(not any(t and (t in row["prompt"] or t in answer) for t in forbidden),
            "special-token injection")
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": row["prompt"]}]
    complete = messages + [{"role": "assistant", "content": answer}]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                           enable_thinking=False)
    full = tokenizer.apply_chat_template(complete, tokenize=False, add_generation_prompt=False,
                                         enable_thinking=False)
    eos = tokenizer.eos_token_id
    require(tokenizer.eos_token == "<|im_end|>" and type(eos) is int, "wrong EOS")
    require(prompt.endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n")
            and full == prompt + answer + tokenizer.eos_token + "\n", "template boundary mismatch")
    prompt_ids = ids_from_template(tokenizer, messages, generation=True)
    full_ids = ids_from_template(tokenizer, complete, generation=False)
    require(prompt_ids == tokenizer.encode(prompt, add_special_tokens=False)
            and full_ids == tokenizer.encode(full, add_special_tokens=False)
            and full_ids[:len(prompt_ids)] == prompt_ids, "token prefix mismatch")
    tail = full_ids[len(prompt_ids):]
    require(tail.count(eos) == 1, "completion must contain one EOS")
    stop = tail.index(eos)
    require(decode(tokenizer, tail[stop+1:]) == "\n" and decode(tokenizer, tail[:stop]) == answer,
            "completion mismatch")
    completion = tail[:stop+1]
    ids = prompt_ids + completion
    require(len(ids) <= max_length, "would truncate JSON or EOS; reject")
    return {"input_ids": ids, "labels": [-100] * len(prompt_ids) + completion,
            "attention_mask": [1] * len(ids)}


class CompletionCollator:
    """CPU tensor collator intended for future v2 trainer integration."""
    def __init__(self, pad_id, eos_id, side="right"):
        require(type(pad_id) is int and type(eos_id) is int and side in ("left", "right"),
                "invalid padding")
        self.pad_id, self.eos_id, self.side = pad_id, eos_id, side

    def __call__(self, records):
        import torch
        require(bool(records), "empty batch")
        width = max(len(r["input_ids"]) for r in records)
        batch = {k: [] for k in ("input_ids", "labels", "attention_mask")}
        for row in records:
            ids, labels, mask = (row[k] for k in batch)
            require(len(ids) == len(labels) == len(mask) and mask == [1] * len(ids),
                    "malformed token record")
            supervised = next((i for i, value in enumerate(labels) if value != -100), len(labels))
            require(0 < supervised < len(ids) and labels[supervised:] == ids[supervised:]
                    and labels[-1] == self.eos_id, "invalid completion labels")
            n = width - len(ids)
            for key, padding in (("input_ids", [self.pad_id] * n), ("labels", [-100] * n),
                                 ("attention_mask", [0] * n)):
                values = row[key]
                batch[key].append(padding + values if self.side == "left" else values + padding)
        return {key: torch.tensor(value, dtype=torch.long, device="cpu") for key, value in batch.items()}


def verify_loader(tokenizer, records, side):
    from torch.utils.data import DataLoader
    collator = CompletionCollator(tokenizer.pad_token_id, tokenizer.eos_token_id, side)
    loader = DataLoader(records, batch_size=2, shuffle=False, num_workers=0, collate_fn=collator)
    cursor = 0
    for batch in loader:
        require(set(batch) == {"input_ids", "labels", "attention_mask"}, "wrong batch fields")
        require(all(t.device.type == "cpu" for t in batch.values()), "non-CPU batch")
        for ids, labels, mask in zip(*(batch[k].tolist() for k in ("input_ids", "labels", "attention_mask"))):
            row = records[cursor]
            active = [i for i, bit in enumerate(mask) if bit]
            require([ids[i] for i in active] == row["input_ids"] and
                    [labels[i] for i in active] == row["labels"] and
                    all(labels[i] == -100 for i, bit in enumerate(mask) if not bit),
                    "padding/prompt label leakage")
            require(labels[active[-1]] == tokenizer.eos_token_id, "EOS mask lost")
            cursor += 1
    require(cursor == len(records), "missing batch members")
    return cursor


def fixtures():
    # These are regression examples created for CI, not the private dataset or a benchmark.
    pairs = [
        ("fixture-channel", "Offline fader note for channel 88.", "clarify"),
        ("fixture-channel", "Offline fader note for non-integer channel 7.25.", "clarify"),
        ("fixture-protocol", "Unsupported protocol for a fictional demonstration rig.", "refuse_unsupported"),
        ("fixture-protocol", "Unidentified protocol for a fictional rehearsal device with no specification.", "refuse_unsupported"),
        ("fixture-evidence", "Missing calibration: can a reading establish safety?", "preserve_unknown"),
        ("fixture-evidence", "No measurement: can we confirm the sound result?", "preserve_unknown"),
        ("fixture-notes", "offline fader note channel 5 normalized 0.25", "propose_offline"),
        ("fixture-notes", "offline eq note frequency 800 hz gain -2 db q 7", "propose_offline"),
    ]
    rows = []
    for n, (family, prompt, action) in enumerate(pairs):
        target = gate.evaluate_decision(prompt)
        require(target["action"] == action, "fixture classification mismatch")
        rows.append({"candidate_id": f"fixture-{n}", "family_group": family, "prompt": prompt,
                     "target": target, "content_review_status": REVIEW,
                     "training_approved": False, "provenance": "original_synthetic"})
    holdout = {"candidate_ids": ["fixture-holdout"], "families": ["fixture-eval"],
               "prompt_sha256": [prompt_digest("Novel regression holdout identity.")]}
    splits = {"fixture-channel": "train", "fixture-protocol": "train",
              "fixture-evidence": "validation", "fixture-notes": "validation"}
    return rows, holdout, splits


def bundle_bytes(rows, holdout, splits):
    data = ("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n").encode()
    index = json.dumps(holdout, sort_keys=True).encode()
    manifest = {"purpose": "v2_pipeline_dry_run", "model": MODEL_ID, "revision": REVISION,
                "dataset_sha256": sha(data), "holdout_sha256": sha(index),
                "family_splits": splits, "row_count": len(rows)}
    return data, json.dumps(manifest).encode(), index


@contextmanager
def pinned_tokenizer():
    """Download allowlisted tokenizer/config assets only, never model weights."""
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer
    with tempfile.TemporaryDirectory(prefix="qwen-v2-loader-") as cache:
        snapshot = Path(snapshot_download(repo_id=MODEL_ID, revision=REVISION,
                         allow_patterns=sorted(ALLOWED_FILES), cache_dir=cache,
                         token=False, repo_type="model", max_workers=2))
        require(snapshot.name == REVISION, "wrong pinned snapshot")
        require(all(p.relative_to(snapshot).as_posix() in ALLOWED_FILES
                    for p in snapshot.rglob("*") if p.is_file()), "unexpected asset")
        tokenizer = AutoTokenizer.from_pretrained(str(snapshot), local_files_only=True,
                                                  trust_remote_code=False, token=False)
        yield tokenizer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--dataset", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--holdout-index", type=Path)
    args = parser.parse_args()
    if args.self_test and not any((args.dataset, args.manifest, args.holdout_index)):
        bundle = bundle_bytes(*fixtures())
    elif not args.self_test and all((args.dataset, args.manifest, args.holdout_index)):
        bundle = tuple(read_bounded(p) for p in (args.dataset, args.manifest, args.holdout_index))
    else:
        parser.error("choose --self-test or all three local input paths")
    splits = load_bundle(*bundle)
    with pinned_tokenizer() as tokenizer:
        counts = {}
        for split, rows in splits.items():
            records = [tokenize_row(tokenizer, row) for row in rows]
            counts[split] = {side: verify_loader(tokenizer, records, side) for side in ("left", "right")}
        # Prove no truncation is silently accepted by this entry point.
        try:
            tokenize_row(tokenizer, splits["train"][0], max_length=1)
        except ValueError as exc:
            require("truncate" in str(exc), "unexpected truncation test result")
        else:
            raise AssertionError("truncation accepted")
        print(json.dumps({"status": "dry_run_passed", "model": MODEL_ID, "revision": REVISION,
                          "dataset_sha256": sha(bundle[0]), "split_batch_counts": counts,
                          "training_started": False, "weights_loaded": False}, sort_keys=True))


if __name__ == "__main__":
    main()
