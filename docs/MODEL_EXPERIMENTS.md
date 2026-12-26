# Model Experiments and Benchmark Protocol

## Purpose

Every training, fine-tuning, inference, or evaluation run must be reproducible and traceable to an immutable code revision, model checkpoint, dataset version, and hardware/software environment.

## Required run metadata

- Experiment ID and UTC start/end timestamps.
- Git commit SHA and branch.
- Model family, exact repository/checkpoint ID, checkpoint revision, license, quantization, adapter revision, and runtime.
- Dataset name/version, source, license, rights status, preprocessing version, and split manifest.
- Task definition, class map / label schema, thresholds, and evaluation script revision.
- Hardware: CPU, GPU, VRAM/unified memory, system RAM, OS, driver, runtime and dependency versions.
- Configuration: seed, batch size, sample rate, window/hop size, precision, concurrency, warm-up count, and measured repetitions.
- Raw artifact locations and hashes. Do not store private audio or secrets in Git.

## Required benchmark metrics

| Metric | Unit | Notes |
|---|---:|---|
| End-to-end latency | ms | Report p50, p95, and p99 where possible; include warm/cold distinction |
| Throughput | samples/sec or audio-seconds/sec | State unit and concurrency |
| Peak memory | MB | Distinguish RAM from GPU/VRAM/unified memory |
| False alarms | events/hour | Report test duration and event definition |
| Misses | count and rate | Include denominator / number of ground-truth events |
| Precision / recall / F1 | score | Include class-wise and macro values for imbalanced tasks |
| Calibration | ECE / Brier or documented alternative | Record calibration set and method |
| Open-set rejection | rate and threshold | Needed when unknown sounds must not be forced into known classes |
| Failure / timeout rate | % | Include number of attempted examples |

## Evaluation rules

- Split by show, venue, session, performer/actor, and/or recording device where relevant. Never rely on random clip splits when related clips can leak across partitions.
- The current 5,000-row synthetic theatre dataset has no actor-identity column. It cannot support actor-disjoint or performer-generalization claims until identity metadata and a group-disjoint split manifest are supplied.
- Keep train, validation, and test manifests immutable and versioned.
- Tune thresholds and calibration only on validation data. Evaluate once on the held-out test set.
- Report class imbalance, missing labels, rights status, and known domain gaps.
- Include a deterministic baseline before comparing learned models.
- Run the same evaluation protocol on the M4 MacBook Pro (16 GB unified memory) and Windows Ryzen 5 2600 / 16 GB DDR4 / GTX 1660 (6 GB) where runtime compatibility allows.
- Record unavailable metrics as null with a reason. Never fabricate or estimate benchmark values.
- A successful training process is not evidence of useful model performance. Compare against baseline and report confidence / limitations.

## Run status vocabulary

- planned: specification exists; no run started.
- running: process started and metadata captured.
- completed: process ended and artifacts plus required measurements were validated.
- failed: process failed; preserve logs and failure reason.
- cancelled: intentionally stopped; preserve partial metadata.

## Repository artifact layout

    experiments/
      README.md
      benchmark-results.csv
      runs/<experiment-id>/
        run.json
        metrics.json
        environment.json
        notes.md
        artifacts.sha256

Commit metadata and small reports. Store large checkpoints, raw recordings, and restricted artifacts in an approved storage location; reference them by URI and checksum without committing their contents.

## Current baseline state

No verified theatre-domain benchmark scores are registered in this repository yet. The optional scripts/train_lora.py exists, and the user reports a prior training run on an Acer computer using **Qwen3-0.6B**. The model family and size are identified from project discussion, but the exact checkpoint/revision, run configuration, dataset details, logs, artifacts, and measurements have not yet been recovered from the computer. Preserve the reported prior work; do not mark it as nonexistent, recreate it, or invent a run record. Register it when the local artifacts can be inspected. A completed training process alone does not establish model quality. Do not enter benchmark results until the exact metadata and measurements are available.

## Hardware-flexible training

The optional training entry point supports CPU, CUDA, and Apple MPS device selection. Auto mode prefers CUDA, then MPS, then CPU. Reduced precision is enabled automatically only for CUDA; CPU/MPS default to FP32. This is a compatibility path, not a promise that every model fits every machine or that CPU training will be fast.

Install training-only dependencies with `python -m pip install -r requirements-training.txt`. Example CPU run:

```bash
python scripts/train_lora.py --base <verified-model-id-or-local-path> --device cpu --precision fp32 --out out/<new-run-id>
```

Every new output directory is created exclusively; existing directories are refused to protect checkpoints. The run record captures the dataset SHA-256, Git revision, actual CPU/GPU/RAM/OS, Python and framework versions, device, precision, training configuration, timestamps, duration, status, and trainer logs. Failed runs retain their output directory and failure details. Inspect the environment and storage budget before launching a run; do not use paid compute without explicit approval.

Candidate research is tracked in [MODEL_CANDIDATES.md](MODEL_CANDIDATES.md). The prior Acer run must be recovered using [ACER_TRAINING_RECOVERY.md](ACER_TRAINING_RECOVERY.md); do not infer its exact checkpoint, revision, or runtime from the candidate list.

### Qwen3 tool-call SFT adapter and readiness limits

The experimental training entry point now supports a Qwen3-specific prompt/completion adapter in `theatre_ai/qwen_chat.py`. It uses the official tokenizer `apply_chat_template` with explicit JSON Schema definitions for `osc_encode`, `msc_build`, and `clamp_eq_proposal`. The completion target is Qwen3's native function-call JSON followed by `<|im_end|>`. TRL's `completion_only_loss=True` is required; the script refuses to continue if the installed TRL version does not expose completion-only loss or model revision initialization. User prompts and tool results are not loss targets. The current dataset has no assistant message after the tool result, so this experiment trains function selection and argument generation only; it does not train post-tool explanation or tool-result interpretation.

For `Qwen/Qwen3-0.6B`, the script defaults to the immutable upstream revision `c1899de289a04d12100db370d81485cdf75e47ca`. Other remote model IDs require `--revision` with an immutable commit SHA. Local model paths are recorded as local and are not equivalent to a Hub commit pin; record a separate checkpoint hash manifest before treating a local run as reproducible. The official Qwen3 tokenizer template and model metadata were inspected, but the training adapter has not yet been exercised against downloaded model weights or a real TRL training run.

Training and the deterministic baseline now share the same pinned dataset validation and stratified 70/15/15 split implementation. The held-out test partition is recorded but is never passed to the trainer or evaluated during training. Run a separate evaluation against that partition before making performance claims. A passing serialization unit test is not evidence of model performance, and no training was launched as part of this change.
