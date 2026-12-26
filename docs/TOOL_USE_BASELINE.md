# Deterministic Theatre-Tool Baseline

## Purpose and limits

This is the first reproducible evaluation target for the repository's theatre-tool
workflow. It measures whether a transparent, hand-written parser can route the
repository's synthetic request templates to the correct existing tool and
reconstruct the expected arguments and deterministic tool output.

It is **not** a trained-model benchmark, real-world language-understanding
result, live-console test, or audio-recognition evaluation. It does not load a
checkpoint, call an external model, train, download model weights, connect to
hardware, or transmit OSC/MSC commands.

## Dataset and split

- Source: `data/sft_tools.jsonl` (500 synthetic tool-use examples).
- Supported actions: `osc_encode`, `msc_build`, and `clamp_eq_proposal`.
- The script pins the Git blob SHA-1 of the source dataset. If the file changes,
  evaluation stops until the dataset revision is deliberately reviewed.
- A deterministic, stratified 70/15/15 train/validation/test assignment is
  generated from the pinned dataset hash and seed. Only the test partition is
  evaluated. The split manifest is emitted as an artifact with every run.
- The parser does not train on or read tool-call labels. It parses the user
  request using explicit rules and calls the repository's existing deterministic
  tool functions.

The split's train and validation partitions are reserved for future model
development. Do not use the held-out test partition for prompt/rule tuning.

## Metrics

The existing benchmark runner reports tool-selection precision, recall,
macro-F1, per-class support, and parser/tool execution latency percentiles.
The baseline report additionally records:

- Tool-selection accuracy.
- Exact tool-argument match rate.
- Exact deterministic tool-output match rate.
- Parse failures and per-tool test-set counts.

Latency covers only the local rule parser and deterministic tool function. It
must not be described as model inference latency. Memory, calibration, audio
throughput, and false alarms/hour are not measured by this task.

## Running locally

```bash
python -m pip install -r requirements.txt
python -m unittest tests.test_tool_baseline
python scripts/evaluate_tool_baseline.py --output-dir artifacts/tool-baseline
python scripts/benchmark.py \
  --metadata artifacts/tool-baseline/metadata.json \
  --predictions artifacts/tool-baseline/predictions.jsonl \
  --output-dir artifacts/benchmark-runs \
  --summary-csv artifacts/benchmark-results.csv \
  --experiment-id local-tool-baseline
```

The script refuses to overwrite existing artifact files. Choose a new output
directory for each run.

## GitHub Actions

After this workflow is merged to the default branch, run
**Actions → tool-use-baseline → Run workflow**. It is manual-only, uses
GitHub-hosted compute, installs runtime dependencies only, and uploads the
split manifest, predictions, metadata, baseline-specific metrics, and the
existing benchmark runner's JSON/CSV outputs as a 14-day artifact.

No secrets or paid model services are required. The workflow does not commit
results back to the repository or deploy anything.

## Relationship to the Acer training run

This baseline is independent of the earlier user-reported Acer training run.
It neither replaces nor reconstructs that run. When the original checkpoint,
configuration, logs, and provenance are available, a separate inference adapter
can generate predictions for the same task and held-out split. The trained model
must then be evaluated separately; do not substitute baseline results for model
results.
