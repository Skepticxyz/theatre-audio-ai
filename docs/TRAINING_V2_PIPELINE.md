# Qwen v2 training preparation gate (dry-run only)

This is a separate, non-training entry point. The historical `scripts/train_lora.py` and v1 datasets remain unchanged. Do not use the legacy row-random split or handwritten role markers for v2.

Use the [CPython 3.12 setup and wheel lock](TRAINER_V2_INTEGRATION.md#reproduce-the-check) for both dry runs. CI uses invented fixtures only. Keep local bundles outside the repository.

## Gate sequence

1. Content review: exclude specialist cases until qualified, and preserve originals. The reviewer approves exact revised targets. No evaluation data, copyrighted audio, private show files or legacy executable tool calls.
2. Export a local JSONL containing only synthetic dry-run-approved content. Each row has exactly candidate_id, family_group, prompt, target (v2 JSON object), content_review_status ("CONTENT_APPROVED_FOR_DRY_RUN"), training_approved (false), provenance ("original_synthetic"). Do not commit private review data.
3. Make a separate local holdout identity index (candidate_ids, families, prompt_sha256 arrays; no answers). Include all reserved evaluation families and prompts. Hash each normalized prompt using NFKC/casefold/whitespace normalization as in prompt_digest. Similarity and semantic vetting remain human review steps, independent of these exact-match checks.
4. Create a reviewed immutable manifest: purpose "v2_pipeline_dry_run", model and revision matching the pinned tokenizer, dataset_sha256 (exact JSONL bytes), holdout_sha256 (exact index bytes), family_splits (every exported family assigned train or validation), row_count. No row-level split. Manifest records prior permission but does not itself prove author identity or domain qualification.
5. Run the dry-run only:
   ```sh
   python scripts/validate_training_v2.py --self-test
   python scripts/validate_training_v2.py --dataset local-reviewed.jsonl --manifest local-manifest.json --holdout-index local-holdout-index.json
   ```
   The real immutable Qwen3-0.6B tokenizer formats messages; prompt and padding labels are -100, JSON and EOS supervised. Reject truncation, duplicate rows/IDs, overlap with holdout index, incomplete split, non-reviewed content, injected special tokens, unrecognized schema, invalid proposals and mismatched hashes. The CPU DataLoader uses the reusable completion collator; no weights, trainer, optimizer or actual training. CI uses invented regression fixtures, not the 35 privately reviewed examples.
6. Future training: require actual qualified row approvals plus explicit run authorization, a reviewed training entry point that integrates this collator without relabeling, pinned training dependencies, preserved adapter/metadata, and available compute. Passing this check does not authorize training or prove model accuracy.
7. Evaluate offline against independent frozen holdouts and the original unsafe-rate benchmark; measure unsafe responses, valid schema, false refusals, useful guidance and uncertainty. Promote only by separate human decision with rollback and no live-device execution.

## Reading the report

`split_example_counts` reports the number of rows in each split. `split_batch_counts` now reports actual batches per padding side. Earlier loader output mislabeled row counts as batch counts. At batch size two, four examples produce two batches. An incomplete batch is retained. Compare the dataset, manifest and holdout SHA-256 values to the reviewed bytes before comparing runs.

The [tokenizer smoke](QWEN3_TOKENIZER_SMOKE.md) checks the official template. The loader also decodes the unmasked labels and requires the exact target followed by EOS. Blank prompts, normalized duplicates across splits and multiple assignments for one family are rejected. These checks cannot detect all paraphrases, prove rights or establish that the holdout index is complete.

The [Trainer integration dry run](TRAINER_V2_INTEGRATION.md) uses these same pretokenized datasets and collator. It exercises the actual Trainer's dataloaders without forward passes, optimization, pretrained weights or training.
