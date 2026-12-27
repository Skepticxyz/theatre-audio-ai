# Independent audio flashcard experiment

This is a **separate educational text-QA experiment**, not a benchmark of Theatre Audio AI's offline decision contract, live sound, or product readiness. The original archive remains private. No model weights, source training/test rows, private Drive URLs or benchmark answers are included.

## Evidence

- Archive integrity checked; train/test/examples digests matched its manifest; adapter safetensors digest matched the training record. Header: 56 FP32 tensors, 573,440 parameters. No arbitrary package code was executed; no new inference or training was run in review.
- The saved run reports 48 original synthetic questions, two epochs, 24 optimizer steps. 24 distinct test prompts, 6 per topic. The stored score totals agree with the stored answer flags and exact text match; recorded decoder requires EOS, ignores capitalization/whitespace/trailing periods. The actual generation and EOS were not independently rerun.
- The frozen base matched 1/24 (4.2%); the adapter matched 10/24 (41.7%), a 37.5-percentage-point improvement. Topic scores: terminology 0→2/6, signal flow 1→3/6, acoustics 0→2/6, arithmetic 0→3/6. Reference-token loss 3.358→0.761. Formatting-normalized secondary score reported by archive: 5/24→10/24. The adapter still missed 14/24 questions, including arithmetic, signal-chain order and acoustics confusions.
- 72 normalized unique question strings; 11 answer strings shared across train and test. Some test concepts rephrase training. Exact overlap between the independent train/test prompts and the 60 currently indexed project evaluation questions was zero; this is not a semantic leakage audit.

## Integration boundary

The base revision matches the pinned v2 tokenizer. The package's native template, completion-only loss, CPU configuration and LoRA hyperparameters are useful engineering references, not a substitute for the project's approved JSON targets, family-disjoint split, or real PEFT training path. Its short-answer adapter has not been evaluated on project safety, schema or useful offline reasoning. Keep it offline, separate and unpromoted. Existing project safety scores remain unchanged.

Source commit, exact UTC run timestamps, machine CPU model, peak memory and latency were not captured in the available package; use null rather than inventing results. Archive and adapter hashes in [artifacts.sha256](artifacts.sha256) identify the private artifacts without exposing a private link. See [hardware planning](../../../docs/TRAINING_HARDWARE_AND_SCALE.md) and the [experiment protocol](../../../docs/MODEL_EXPERIMENTS.md).
