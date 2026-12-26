"""Run the Acer intent comparison offline with local model and adapter directories."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"

import psutil
import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

from acer_schema import SYSTEM_PROMPT
from score_acer import ARCHIVE, ROOT, read_rows, score

sys.path.insert(0, str(ROOT))
from app.main import chat_action


def parser_row(case):
    start = time.perf_counter()
    try:
        result = chat_action(case["request"])
    except Exception as exc:
        # Preserve one failure record per request, as in the original comparison.
        result = {"error": type(exc).__name__}
    ms = round((time.perf_counter() - start) * 1000, 5)
    if "address" in result:
        route = "osc_fader"
    elif "command" in result:
        route = "msc_go"
    elif "cuts" in result:
        route = "eq_notch"
    elif "error" in result:
        route = "error"
    elif result.get("message", "").startswith("Provide a notch"):
        route = "clarification prompt"
    else:
        route = "fallback"
    return dict(id=case["id"], request=case["request"], route=route, output=result, ms=ms)


def generate(model, tokenizer, cases, path):
    model.eval()
    process = psutil.Process()
    offset = 0
    with path.open("x", encoding="utf-8") as stream:
        while offset < len(cases):
            size = 1 if offset < 2 else 12
            batch = cases[offset:offset + size]
            texts = [
                tokenizer.apply_chat_template(
                    [{"role": "system", "content": SYSTEM_PROMPT},
                     {"role": "user", "content": case["request"]}],
                    tokenize=False, add_generation_prompt=True, enable_thinking=False,
                )
                for case in batch
            ]
            inputs = tokenizer(texts, padding=True, return_tensors="pt", add_special_tokens=False)
            start = time.perf_counter()
            with torch.inference_mode():
                output = model.generate(
                    **inputs, max_new_tokens=160, do_sample=False,
                    eos_token_id=tokenizer.eos_token_id, pad_token_id=tokenizer.pad_token_id,
                )
            duration = round(time.perf_counter() - start, 4)
            replies = tokenizer.batch_decode(
                output[:, inputs.input_ids.shape[1]:], skip_special_tokens=True
            )
            peak = getattr(process.memory_info(), "peak_wset", None)
            for case, reply in zip(batch, replies, strict=True):
                record = dict(
                    **case, raw=reply.strip(), batch=batch[0]["id"], batch_size=len(batch),
                    seconds_batch=duration, peak_process_mib=round(peak / 1048576, 1) if peak else None,
                )
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
            stream.flush()
            offset += len(batch)
            print(f"{path.stem} {offset}/{len(cases)}", flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("base", "adapter", "out"):
        cli.add_argument("--" + key, type=Path, required=True)
    args = cli.parse_args()
    if not args.base.is_dir() or not args.adapter.is_dir():
        cli.error("Both model directories must already exist locally")
    cases = [
        {k: row[k] for k in ("id", "split", "request", "expected")}
        for row in read_rows(ARCHIVE / "adapter.jsonl")
    ]
    args.out.mkdir(exist_ok=False, parents=True)
    with (args.out / "parser.jsonl").open("x", encoding="utf-8") as stream:
        for case in cases:
            stream.write(json.dumps(parser_row(case)) + "\n")
    torch.set_num_threads(4)
    tokenizer = AutoTokenizer.from_pretrained(args.base, local_files_only=True, padding_side="left")
    tokenizer.padding_side = "left"
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token_id = tokenizer.eos_token_id
    base = AutoModelForCausalLM.from_pretrained(
        args.base, local_files_only=True, dtype=torch.float32, low_cpu_mem_usage=True,
    )
    adapter = PeftModel.from_pretrained(base, str(args.adapter.resolve()), local_files_only=True)
    generate(adapter, tokenizer, cases, args.out / "adapter.jsonl")
    generate(adapter.unload(), tokenizer, cases, args.out / "base.jsonl")
    with (args.out / "scores.json").open("x", encoding="utf-8") as stream:
        json.dump(score(args.out), stream, indent=2)


if __name__ == "__main__":
    main()
