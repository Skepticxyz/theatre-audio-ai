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

## Historical Acer pilot

The [Acer experiment record](../experiments/runs/acer-qwen3-0.6b-balanced-v3-25steps/notes.md) documents a 25-step Qwen3-0.6B LoRA pilot on generated operator commands. The adapter produced valid intent objects on 20/20 boundary requests and chose the expected action on 12/20 (60%). It matched the entire expected intent on 12/25 (48%) validation rows. The two checks used different examples and scoring rules.

The [recovery notes](ACER_TRAINING_RECOVERY.md) identify the original checkpoints, logs and remaining gaps. The record uses `record_status: partially_recovered` and leaves the protocol status unset. Training exited successfully, but the original code was uncommitted and the pilot lacks a comparable held-out evaluation. Keep these measurements out of `experiments/benchmark-results.csv`.

## Hardware-flexible training

The optional training entry point supports CPU, CUDA, and Apple MPS device selection. Auto mode prefers CUDA, then MPS, then CPU. Reduced precision is enabled automatically only for CUDA; CPU/MPS default to FP32. This is a compatibility path, not a promise that every model fits every machine or that CPU training will be fast.

Install training-only dependencies with `python -m pip install -r requirements-training.txt`. Example CPU run:

```bash
python scripts/train_lora.py --base <verified-model-id-or-local-path> --device cpu --precision fp32 --out out/<new-run-id>
```

Every new output directory is created exclusively; existing directories are refused to protect checkpoints. The run record captures the dataset SHA-256, Git revision, actual CPU/GPU/RAM/OS, Python and framework versions, device, precision, training configuration, timestamps, duration, status, and trainer logs. Failed runs retain their output directory and failure details. Inspect the environment and storage budget before launching a run; do not use paid compute without explicit approval.

See [model candidates](MODEL_CANDIDATES.md) for future experiments. The Acer pilot used a separate local training script with a different command format.

### Training-script readiness limitation

The optional LoRA script is experimental scaffolding, not a validated tool-calling training pipeline. It currently serializes messages with project-specific role markers and JSON tool-call payloads; it does **not** apply a model-specific tokenizer chat template or verify that the chosen checkpoint's native tool-call schema, special tokens, and assistant/tool turn structure match that serialization. Before any meaningful training run, implement and test the selected model's native format. The script evaluates the validation split and saves checkpoints at each epoch; the held-out test indices are recorded but are not evaluated by the training script. Run the separate benchmark/evaluation workflow against that held-out partition before making performance claims.
