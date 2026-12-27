# Qwen v2 Trainer integration — dry-run only

PR #24 verified the approved-content loader and family-locked data split. This entry point integrates those same functions into Hugging Face Transformers Trainer. It does not use a text column, TRL SFT preprocessing, handwritten role markers, or another split operation.

- `prepared_trainer_inputs` consumes the result of the v2 bundle gate and builds pretokenized train and validation datasets, the verified completion-only collator, and the pinned tokenizer. The independently held-out index is not a dataset.
- The actual Trainer and Accelerate dataloaders are inspected for exact multiset membership, including incomplete final batches, input IDs, label masks, attention masks and supervised EOS, with left and right padding.
- The model-shaped probe is a tiny locally initialized Qwen3 architecture; its forward method and the Trainer's train, optimizer, evaluation/prediction and checkpoint methods raise. No pretrained model weights are fetched, no optimizer or checkpoint is created, and the global step remains zero. This is not an accuracy test or a successful fine-tune.
- CPU runner and fixture-only CI stay free; private candidate data remains outside GitHub. The local private dry-run command accepts the exact existing review bundle.

```sh
python scripts/train_lora_v2.py --self-test
python scripts/train_lora_v2.py --dataset local-reviewed.jsonl --manifest local-manifest.json --holdout-index local-holdout-index.json
```

Before any real LoRA optimization, approve the exact versioned training rows (not dry-run-only rows), preserve independent semantic/benchmark holdouts, create an explicitly authorized training manifest, integrate the reviewed real Qwen checkpoint and PEFT adapter using the same pretokenized datasets/collator, pin and audit the chosen training runtime, and record run metadata and rollback. Training and model promotion remain separate approvals. Legacy v1 training is unchanged. References: [Transformers Trainer](https://huggingface.co/docs/transformers/main_classes/trainer), [Accelerate releases](https://github.com/huggingface/accelerate/releases).
