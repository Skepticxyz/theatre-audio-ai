#!/usr/bin/env python3
"""Integrate the verified v2 loader with Hugging Face Trainer, dry-run only.

This entry point cannot train or load pre-trained model weights. It creates a
tiny locally initialized Qwen-shaped probe solely to exercise real Trainer
dataloaders and confirm exactly which tokens would be supervised.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.validate_training_v2 import (
    CompletionCollator, MODEL_ID, REVISION, bundle_bytes, bundle_hashes, fixtures, load_bundle,
    pinned_tokenizer, read_bounded, require, tokenize_row,
)

SEED = 20261225


def prepared_trainer_inputs(tokenizer, splits, side="right"):
    """Direct pretokenized datasets; no TRL text preprocessing or re-splitting.

    Callers must pass the result of load_bundle. The future authorized trainer
    can reuse this exact adapter; the present entry point accepts dry-run only.
    """
    require(set(splits) == {"train", "validation"} and all(splits.values()),
            "two nonempty verified splits required")
    family_sets = {name: {r["family_group"] for r in rows} for name, rows in splits.items()}
    require(not family_sets["train"] & family_sets["validation"], "family split overlap")
    records = {name: [tokenize_row(tokenizer, r) for r in rows] for name, rows in splits.items()}
    return {
        "train_dataset": records["train"],
        "eval_dataset": records["validation"],
        "data_collator": CompletionCollator(tokenizer.pad_token_id, tokenizer.eos_token_id, side),
        "processing_class": tokenizer,
    }


def record_key(ids, labels):
    return tuple(ids), tuple(labels)


def inspect_trainer_loader(loader, expected_records, eos_id):
    """Verify exact effective membership and labels after Trainer/Accelerate.

    Trainer may shuffle train rows. Compare a multiset instead of depending on
    order, including an incomplete final batch. Never print target content.
    """
    import torch
    expected = Counter(record_key(r["input_ids"], r["labels"]) for r in expected_records)
    seen = Counter()
    batches = 0
    for batch in loader:
        require(set(batch) == {"input_ids", "attention_mask", "labels"}, "unexpected batch fields")
        require(all(t.dtype == torch.long and t.device.type == "cpu" for t in batch.values()),
                "non-CPU or non-integer batch")
        require(batch["input_ids"].shape == batch["attention_mask"].shape ==
                batch["labels"].shape and batch["input_ids"].ndim == 2, "wrong batch shape")
        for ids, mask, labels in zip(*(batch[k].tolist() for k in ("input_ids", "attention_mask", "labels"))):
            require(set(mask) <= {0, 1} and any(mask), "invalid attention mask")
            require(all(label == -100 for label, bit in zip(labels, mask) if not bit),
                    "padding supervised")
            active_ids = [value for value, bit in zip(ids, mask) if bit]
            active_labels = [label for label, bit in zip(labels, mask) if bit]
            prefix = next((i for i, x in enumerate(active_labels) if x != -100), len(active_labels))
            require(0 < prefix < len(active_labels), "missing prompt mask or completion")
            require(active_labels[prefix:] == active_ids[prefix:] and active_labels[-1] == eos_id,
                    "supervision changed")
            seen[record_key(active_ids, active_labels)] += 1
        batches += 1
    require(seen == expected, "Trainer dropped, duplicated, moved or changed records")
    return {"examples": sum(seen.values()), "batches": batches}


def blocked(*args, **kwargs):
    raise RuntimeError("TRAINING_DISABLED: only dataloader inspection is authorized")


def make_probe(vocab_size, pad_id, eos_id):
    """Tiny, locally initialized architecture for interface checks only."""
    import torch
    from transformers import Qwen3Config, Qwen3ForCausalLM

    class NoForwardProbe(Qwen3ForCausalLM):
        def forward(self, input_ids=None, attention_mask=None, labels=None, **kwargs):
            return blocked()

    torch.manual_seed(SEED)
    return NoForwardProbe(Qwen3Config(
        vocab_size=vocab_size, hidden_size=16, intermediate_size=32,
        num_hidden_layers=1, num_attention_heads=2, num_key_value_heads=1,
        head_dim=8, max_position_embeddings=1024, tie_word_embeddings=True,
        pad_token_id=pad_id, eos_token_id=eos_id,
    ))


def run_trainer_dry_run(tokenizer, splits, side):
    from transformers import Trainer, TrainingArguments

    class NoTrainingTrainer(Trainer):
        # A structural guard, not a claim that user-editable code is a sandbox.
        train = blocked
        evaluate = blocked
        predict = blocked
        training_step = blocked
        compute_loss = blocked
        create_optimizer = blocked
        create_optimizer_and_scheduler = blocked
        save_model = blocked

    probe = make_probe(len(tokenizer), tokenizer.pad_token_id, tokenizer.eos_token_id)
    inputs = prepared_trainer_inputs(tokenizer, splits, side)
    with tempfile.TemporaryDirectory(prefix="taai-trainer-probe-") as directory:
        args = TrainingArguments(
            output_dir=directory, use_cpu=True,
            per_device_train_batch_size=2, per_device_eval_batch_size=2,
            remove_unused_columns=False, dataloader_drop_last=False,
            dataloader_num_workers=0, dataloader_pin_memory=False,
            eval_strategy="no", save_strategy="no", logging_strategy="no",
            report_to=[], disable_tqdm=True, seed=SEED, data_seed=SEED,
            label_names=["labels"],
        )
        require(args.world_size == 1, "single-process dry-run only")
        trainer = NoTrainingTrainer(model=probe, args=args, **inputs)
        require(trainer.optimizer is None and trainer.lr_scheduler is None,
                "optimizer or scheduler unexpectedly created")
        require(trainer.data_collator is inputs["data_collator"], "collator replaced")
        train = inspect_trainer_loader(trainer.get_train_dataloader(),
                                       inputs["train_dataset"], tokenizer.eos_token_id)
        validation = inspect_trainer_loader(trainer.get_eval_dataloader(),
                                            inputs["eval_dataset"], tokenizer.eos_token_id)
        require(trainer.state.global_step == 0 and trainer.optimizer is None
                and trainer.lr_scheduler is None, "unexpected training activity")
        require(all(p.grad is None for p in probe.parameters()), "unexpected gradients")
        require(not list(Path(directory).glob("checkpoint-*")), "unexpected checkpoint")
        # Explicitly exercise the guard without reaching Trainer.train.
        try:
            trainer.train()
        except RuntimeError as exc:
            require("TRAINING_DISABLED" in str(exc), "wrong training guard")
        else:
            raise AssertionError("training guard did not reject")
    return {"train": train, "validation": validation}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--dataset", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--holdout-index", type=Path)
    args = parser.parse_args()
    if args.self_test and not any((args.dataset, args.manifest, args.holdout_index)):
        # Independent regression fixtures only. Remove a member so the real
        # Trainer test exercises an odd final batch as well as dynamic padding.
        rows, holdout, families = fixtures()
        bundle = bundle_bytes(rows[:-1], holdout, families)
    elif not args.self_test and all((args.dataset, args.manifest, args.holdout_index)):
        bundle = tuple(read_bounded(p) for p in (args.dataset, args.manifest, args.holdout_index))
    else:
        parser.error("choose --self-test or all three local input paths")
    splits = load_bundle(*bundle)
    with pinned_tokenizer() as tokenizer:
        counts = {side: run_trainer_dry_run(tokenizer, splits, side) for side in ("left", "right")}
    print(json.dumps({
        "status": "trainer_integration_passed", "model": MODEL_ID, "revision": REVISION,
        **bundle_hashes(bundle), "counts": counts, "seed": SEED,
        "transformers": importlib.metadata.version("transformers"),
        "accelerate": importlib.metadata.version("accelerate"),
        "torch": importlib.metadata.version("torch"),
        "training_started": False, "pretrained_weights_downloaded": False,
        "optimizer_created": False, "global_steps": 0,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
