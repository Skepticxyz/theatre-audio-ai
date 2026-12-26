#!/usr/bin/env python3
"""Experimental, Qwen-template-aware LoRA SFT scaffolding.

This trains only the assistant function-call completion for the supported
synthetic tool dataset. It does not execute tools, transmit OSC/MSC, or control
live equipment. Install optional dependencies from requirements-training.txt.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import inspect
import json
import os
import platform
import re
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from theatre_ai.qwen_chat import QWEN3_MODEL_ID, QWEN3_REVISION, prompt_completion
from scripts.evaluate_tool_baseline import build_split_assignments, load_examples


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1048576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_value(*args: str) -> str | None:
    try:
        return subprocess.check_output(
            ["git", *args], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def total_memory_mb() -> int | None:
    try:
        return int(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 1048576)
    except (ValueError, OSError, AttributeError):
        return None


def version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def resolve_revision(base: str, requested: str | None) -> str | None:
    """Require immutable revisions for remote model IDs; pin the known Qwen candidate."""
    if requested:
        return requested
    if Path(base).exists():
        if requested:
            raise ValueError("local model paths use a separate checkpoint hash manifest; --revision is for Hub repositories")
        return None
    revision = requested or (QWEN3_REVISION if base == QWEN3_MODEL_ID else None)
    if revision is None:
        raise ValueError("remote model IDs require --revision with an immutable commit SHA")
    if not re.fullmatch(r"[0-9a-fA-F]{40}", revision):
        raise ValueError("--revision must be a 40-character immutable commit SHA")
    return revision


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="local model path or Hugging Face repository ID")
    parser.add_argument("--revision", help="immutable model revision; required for remote IDs")
    parser.add_argument("--data", default="data/sft_tools.jsonl")
    parser.add_argument("--out", default="out/theatre-v0")
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda", "mps"), default="auto")
    parser.add_argument("--precision", choices=("auto", "fp32", "fp16", "bf16"), default="auto")
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--gradient-accumulation-steps", type=int, default=16)
    parser.add_argument("--max-length", type=int, default=1024)
    parser.add_argument("--seed", type=int, default=20261225)
    args = parser.parse_args()
    if min(args.epochs, args.batch_size, args.gradient_accumulation_steps, args.max_length) < 1:
        parser.error("numeric training settings must be >= 1")

    data = (ROOT / args.data).resolve()
    out = (ROOT / args.out).resolve()
    if not data.is_file():
        parser.error(f"dataset not found: {data}")
    try:
        revision = resolve_revision(args.base, args.revision)
    except ValueError as exc:
        parser.error(str(exc))

    try:
        import torch
        from datasets import Dataset
        from peft import LoraConfig
        from transformers import AutoTokenizer
        from trl import SFTConfig, SFTTrainer
    except ImportError as exc:
        print(f"Install requirements-training.txt first: {exc}", file=sys.stderr)
        return 2

    try:
        # Reuse the exact pinned dataset validation and stratified 70/15/15
        # assignments used by the deterministic baseline.
        examples, dataset_git_sha = load_examples(data)
        raw_rows = [
            json.loads(line)
            for line in data.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        if len(raw_rows) != len(examples):
            raise ValueError("dataset parser row count differs from source rows")
        assignments = build_split_assignments(examples, dataset_git_sha, args.seed)
        train_indices = [i for i in range(len(raw_rows)) if assignments[i] == "train"]
        validation_indices = [i for i in range(len(raw_rows)) if assignments[i] == "validation"]
        test_indices = [i for i in range(len(raw_rows)) if assignments[i] == "test"]
        if not train_indices or not validation_indices or not test_indices:
            raise ValueError("shared train/validation/test split contains an empty partition")

        device = args.device
        if device == "auto":
            if torch.cuda.is_available():
                device = "cuda"
            elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
                device = "mps"
            else:
                device = "cpu"
        if device == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but unavailable")
        if device == "mps" and not (
            getattr(torch.backends, "mps", None) and torch.backends.mps.is_available()
        ):
            raise RuntimeError("MPS requested but unavailable")

        precision = args.precision
        if precision == "auto":
            precision = (
                "bf16"
                if device == "cuda" and getattr(torch.cuda, "is_bf16_supported", lambda: False)()
                else ("fp16" if device == "cuda" else "fp32")
            )
        if precision in ("fp16", "bf16") and device != "cuda":
            raise RuntimeError(f"{precision} is only enabled for CUDA; use auto or fp32 on {device}")
        if out.exists():
            raise FileExistsError(f"refusing to overwrite existing output directory: {out}")
        out.mkdir(parents=True, exist_ok=False)

        tokenizer = AutoTokenizer.from_pretrained(
            args.base, revision=revision, trust_remote_code=False
        )
        rows = [prompt_completion(tokenizer, raw_rows[index]) for index in train_indices + validation_indices]
        train_count = len(train_indices)
        train_data = Dataset.from_list(rows[:train_count])
        validation_data = Dataset.from_list(rows[train_count:])

        lora = LoraConfig(
            r=16,
            lora_alpha=32,
            lora_dropout=0.05,
            task_type="CAUSAL_LM",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        )
        config_values = {
            "output_dir": str(out),
            "per_device_train_batch_size": args.batch_size,
            "per_device_eval_batch_size": 1,
            "gradient_accumulation_steps": args.gradient_accumulation_steps,
            "learning_rate": 1e-4,
            "num_train_epochs": args.epochs,
            "bf16": precision == "bf16",
            "fp16": precision == "fp16",
            "max_length": args.max_length,
            "logging_steps": 10,
            "eval_strategy": "epoch",
            "save_strategy": "epoch",
            "completion_only_loss": True,
            "model_init_kwargs": {"revision": revision} if revision else {},
            "report_to": [],
            "seed": args.seed,
        }
        config_parameters = inspect.signature(SFTConfig.__init__).parameters
        for required in ("completion_only_loss", "model_init_kwargs"):
            if required not in config_parameters:
                raise RuntimeError(
                    f"installed TRL does not support {required}; refusing unmasked or unpinned training"
                )
        if "use_cpu" in config_parameters:
            config_values["use_cpu"] = device == "cpu"
        if "max_length" not in config_parameters and "max_seq_length" in config_parameters:
            config_values["max_seq_length"] = config_values.pop("max_length")
        config = SFTConfig(
            **{key: value for key, value in config_values.items() if key in config_parameters}
        )

        trainer_parameters = inspect.signature(SFTTrainer.__init__).parameters
        trainer_kwargs = {
            "model": args.base,
            "args": config,
            "train_dataset": train_data,
            "eval_dataset": validation_data,
            "peft_config": lora,
        }
        if "processing_class" in trainer_parameters:
            trainer_kwargs["processing_class"] = tokenizer
        elif "tokenizer" in trainer_parameters:
            trainer_kwargs["tokenizer"] = tokenizer
        else:
            raise RuntimeError("installed TRL exposes no supported tokenizer parameter")

        hardware = {
            "cpu": platform.processor() or platform.machine(),
            "cpu_logical_cores": os.cpu_count(),
            "system_ram_total_mb": total_memory_mb(),
            "gpu": None,
            "gpu_memory_total_mb": None,
            "device": device,
            "os": platform.platform(),
        }
        if device == "cuda":
            properties = torch.cuda.get_device_properties(0)
            hardware.update(
                gpu=properties.name,
                gpu_memory_total_mb=int(properties.total_memory / 1048576),
                cuda=torch.version.cuda,
            )
        elif device == "mps":
            hardware["gpu"] = "Apple Metal Performance Shaders (MPS)"

        meta = {
            "status": "running",
            "started_at_utc": utc_now(),
            "ended_at_utc": None,
            "model_id_or_path": args.base,
            "model_revision": revision or "local-path-unpinned",
            "model_revision_pinned": revision is not None,
            "dataset_path": str(data),
            "dataset_sha256": sha256_file(data),
            "dataset_git_blob_sha1": dataset_git_sha,
            "dataset_examples": len(raw_rows),
            "train_examples": len(train_data),
            "validation_examples": len(validation_data),
            "test_examples": len(test_indices),
            "split_manifest_version": "tool-use-v1",
            "split_method": "shared deterministic stratified 70/15/15 split from evaluate_tool_baseline.py",
            "train_indices": train_indices,
            "validation_indices": validation_indices,
            "test_indices": test_indices,
            "serialization": "Qwen3 tokenizer chat template with JSON Schema tool definitions; assistant function-call completion only",
            "loss_scope": "completion_only_loss; user prompt and tool result are excluded from loss",
            "tool_results_in_prompt": False,
            "git_commit": git_value("rev-parse", "HEAD"),
            "git_branch": git_value("branch", "--show-current"),
            "hardware": hardware,
            "precision": precision,
            "configuration": {
                "epochs": args.epochs,
                "batch_size": args.batch_size,
                "gradient_accumulation_steps": args.gradient_accumulation_steps,
                "max_length": args.max_length,
                "seed": args.seed,
                "lora_rank": 16,
                "lora_alpha": 32,
            },
            "software": {
                "python": platform.python_version(),
                "torch": torch.__version__,
                "transformers": version("transformers"),
                "trl": version("trl"),
                "peft": version("peft"),
                "datasets": version("datasets"),
            },
            "checkpoint_policy": "preserve checkpoints and logs; never overwrite existing outputs",
        }
        run_file = out / "run.json"
        run_file.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        started = time.perf_counter()
        trainer = None
        try:
            trainer = SFTTrainer(**trainer_kwargs)
            trainer.train()
            trainer.save_model(str(out / "final-adapter"))
            meta["status"] = "completed"
            meta["trainer_log_history"] = trainer.state.log_history
        except Exception as exc:
            meta["status"] = "failed"
            meta["failure"] = {
                "type": type(exc).__name__,
                "message": str(exc),
                "traceback": traceback.format_exc(),
            }
            if trainer is not None:
                meta["trainer_log_history"] = trainer.state.log_history
            raise
        finally:
            meta["ended_at_utc"] = utc_now()
            meta["elapsed_seconds"] = round(time.perf_counter() - started, 3)
            run_file.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        print(json.dumps({
            "status": meta["status"],
            "output_dir": str(out),
            "device": device,
            "precision": precision,
            "elapsed_seconds": meta["elapsed_seconds"],
        }, indent=2))
        return 0
    except Exception as exc:
        print(f"training error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
