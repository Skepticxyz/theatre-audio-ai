# Qwen v2 training preparation gate (dry-run only)

This is a separate, non-training entry point. The historical `scripts/train_lora.py` and v1 datasets remain unchanged. Do not use the legacy row-random split or handwritten role markers for v2.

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

See the original pinned tokenizer smoke test and official CPU wheel instructions: https://pytorch.org/get-started/previous-versions/

The separate [Trainer integration dry run](TRAINER_V2_INTEGRATION.md) now reuses these exact pretokenized datasets and collator. It exercises the actual Trainer's dataloaders without forward passes, optimization, pretrained weights or training.

## Targeted cue-safety review intake (R1)

See [30 original cue-safety candidates and guard audit](../data/review/cue-safety-r1.txt). This review-only batch targets the historical ambiguous-cue and live-control errors using six intact families. Exact normalized prompt checks found no matches with the prior 260 candidate, 40 evaluation and 102 historical request records. Semantic/family clearance, exact row approval and schema/guard reconciliation remain outstanding: 6/30 proposed action/reason pairs matched the current deterministic gate; all 25 non-proposal cases remained null and the five inert notes matched. Do not ingest this text file into the loader or change the existing manifests. No evaluation or optimizer eligibility is implied.
