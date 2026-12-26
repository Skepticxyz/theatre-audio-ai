# Acer training recovery

**Partially recovered on 26 December 2026.** The [balanced Qwen3-0.6B pilot](../experiments/runs/acer-qwen3-0.6b-balanced-v3-25steps/notes.md) ran on 24 December. The saved trainer state reached 25 optimizer steps. The original console output reports 1,740.2495 seconds and an overall training loss of 0.5009.

The adapter returned schema-valid output on 20/20 reviewed boundary examples and selected the expected action on 12/20. It matched the full intent on 12 of the first 25 validation rows. These small samples provide preliminary evidence only.

## Preserved evidence

- The pilot directory is `work/training-output/qwen3-theatre-balanced-v3-25steps/` in the original checkout. Use the **balanced v3** directory to distinguish it from the earlier `qwen3-theatre-intents-25steps` run.
- A separate local copy preserves checkpoints 5, 10, 15, 20 and 25, the final adapter, tokenizer, base model, generated dataset, review files and selected scripts. SHA-256 hashes matched the originals. [The manifest](../experiments/runs/acer-qwen3-0.6b-balanced-v3-25steps/artifacts.sha256) lists paths relative to the recovery copy. Its `session-excerpts.json` entry covers the locally saved console excerpts with machine paths removed.
- The original download command identifies `Qwen/Qwen3-0.6B`. All nine cached download records agree on revision `c1899de289a04d12100db370d81485cdf75e47ca`. The model card describes the 0.6B variant.
- [Run metadata](../experiments/runs/acer-qwen3-0.6b-balanced-v3-25steps/run.json) records the historical commands with a shortened Python path. The console reported a gradient checkpointing deprecation warning and aligned the pad token to 151643. Training and both evaluations exited with code 0.

## Outstanding evidence

The checkout contained uncommitted code. Preserve the training script hash and the original session records. Exact process timestamps, the full environment and the validation predictions remain unavailable. File modification times cannot supply process timestamps. Record future evaluations separately under the [experiment protocol](MODEL_EXPERIMENTS.md).

## Checklist for additional recovery

Use these steps for any further evidence. Do not recreate the historical run, overwrite checkpoints or infer missing settings.

### Before touching files

- [ ] Make a read-only inventory of project, model/cache, output, and log directories.
- [ ] Record machine make/model, CPU, GPU, RAM, storage, OS, and available accelerator/runtime.
- [ ] Copy the original run directory to a separate recovery location before opening or modifying it.
- [ ] Preserve timestamps and directory structure where possible.
- [ ] Compute SHA-256 checksums for checkpoints, adapters, configs, logs, tokenizer files, and dataset copies.
- [ ] Do not delete caches or run cleanup commands until the inventory is complete.

### Identify the original run from evidence

- [ ] Exact base model repository/checkpoint ID and immutable revision.
- [ ] Parameter count verified from model config/model card.
- [ ] AI coding agent/tool name and version.
- [ ] Exact terminal command, shell history, working directory, and environment variables (redact secrets).
- [ ] Runtime used (Ollama, llama.cpp, Transformers, or other); do not infer from recollection alone.
- [ ] Training script path and Git commit at the time.
- [ ] Dataset path, hash, preprocessing, and train/validation split.
- [ ] Epochs, batch size, gradient accumulation, learning rate, precision, sequence length, seed, and LoRA settings.
- [ ] Start/end time, exit code, warnings, failures, and completion status.
- [ ] Checkpoint/output paths, intermediate checkpoints, stdout/stderr, and trainer logs.

### Recovery summary file

Create ACER_TRAINING_RUN_RECOVERY.md beside the preserved artifacts. Use this template:

```yaml
record_status: recovered | partially_recovered | pending
recovered_at_utc:
machine:
  make_model:
  cpu:
  gpu:
  ram_gb:
  storage:
  os:
runtime:
  name:
  version:
  python:
  torch:
  transformers:
  ollama_or_llama_cpp_version:
agent:
  name:
  version:
  evidence:
base_model:
  repository_id:
  revision:
  parameter_count:
  license:
dataset:
  path:
  sha256:
  preprocessing:
  split:
training:
  command:
  script:
  git_commit:
  config_path:
  started_at:
  ended_at:
  exit_code:
artifacts:
  output_directory:
  checkpoint_paths: []
  logs: []
  sha256_manifest:
notes:
  confirmed_facts: []
  unresolved_questions: []
```

Use unknown/null for unavailable fields. Distinguish user recollection from filesystem evidence. Never include passwords, tokens, or private credentials.

### After recovery

1. Verify checksums on the preserved copy.
2. Inspect configs and logs before attempting to load a checkpoint.
3. Confirm base model and runtime versions before evaluation.
4. Register the run as recovered or partially recovered.
5. Evaluate the checkpoint separately against the benchmark protocol. Training completion alone is not a quality result.
