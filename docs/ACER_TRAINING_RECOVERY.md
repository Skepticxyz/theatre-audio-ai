# Acer Training-Run Recovery Checklist

The Acer computer is currently unavailable. This checklist is for recovering the prior user-reported training run. Project discussion identifies the model family and size as **Qwen3-0.6B**; the exact upstream checkpoint/revision, runtime, configuration, dataset details, logs, and artifacts still need verification. **Do not recreate the run, overwrite checkpoints, or infer missing settings.**

## Before touching files

- [ ] Make a read-only inventory of project, model/cache, output, and log directories.
- [ ] Record machine make/model, CPU, GPU, RAM, storage, OS, and available accelerator/runtime.
- [ ] Copy the original run directory to a separate recovery location before opening or modifying it.
- [ ] Preserve timestamps and directory structure where possible.
- [ ] Compute SHA-256 checksums for checkpoints, adapters, configs, logs, tokenizer files, and dataset copies.
- [ ] Do not delete caches or run cleanup commands until the inventory is complete.

## Identify the original run from evidence

- [ ] Exact base model repository/checkpoint ID and immutable revision.
- [ ] Parameter count verified from model config/model card.
- [ ] AI coding agent/tool name and version (currently unknown).
- [ ] Exact terminal command, shell history, working directory, and environment variables (redact secrets).
- [ ] Runtime used (Ollama, llama.cpp, Transformers, or other); do not infer from recollection alone.
- [ ] Training script path and Git commit at the time.
- [ ] Dataset path, hash, preprocessing, and train/validation split.
- [ ] Epochs, batch size, gradient accumulation, learning rate, precision, sequence length, seed, and LoRA settings.
- [ ] Start/end time, exit code, warnings, failures, and completion status.
- [ ] Checkpoint/output paths, intermediate checkpoints, stdout/stderr, and trainer logs.

## Recovery summary file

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

## After recovery

1. Verify checksums on the preserved copy.
2. Inspect configs and logs before attempting to load a checkpoint.
3. Confirm base model and runtime versions before evaluation.
4. Register the run as recovered or partially recovered.
5. Evaluate the checkpoint separately against the benchmark protocol. Training completion alone is not a quality result.
