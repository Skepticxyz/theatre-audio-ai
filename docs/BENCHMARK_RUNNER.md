# Offline model benchmark runner

The benchmark CLI evaluates prediction records produced by an inference adapter. It does
**not** download, load, or run a model. This separation keeps inference runtime-specific
and allows the same evaluator to score outputs from both the M4 Mac and GTX 1660 system.

## Input files

Metadata JSON requires `model`, `dataset`, `task`, and `hardware` sections. See
`experiments/templates/run-record.json` for the broader run-record shape. At minimum:

- Model: exact model ID, checkpoint revision, license, runtime.
- Dataset: ID/version/license, rights status, immutable split-manifest reference.
- Task: name; optionally seed and positive_label.
- Hardware: stable hardware ID, CPU, GPU, total memory, OS.

Prediction JSONL uses one object per evaluated clip/window. Each record requires
`y_true` and `y_pred`. Successful records must have non-null labels; failed records
may use null labels when they include a non-empty `error` field. Optional fields include
`latency_ms`, `duration_seconds`, `error`, `ground_truth_event`, and
`predicted_event`. Event flags must be booleans. For false alarms/hour, include
duration on every negative (non-event) record; otherwise the false-alarms/hour rate is reported as unavailable rather than understating the denominator.
For classification metrics, failed records are excluded from the confusion matrix but
remain in the failure-rate denominator.

Install development and test dependencies with `python -m pip install -r requirements-dev.txt`.

## Commands

Validate and calculate without writing outputs:

```bash
python scripts/benchmark.py --metadata experiments/example-metadata.json --predictions experiments/example-predictions.jsonl --dry-run
```

Write a JSON run record and append a CSV row:

```bash
python scripts/benchmark.py --metadata experiments/example-metadata.json --predictions experiments/example-predictions.jsonl --experiment-id m4-baseline-001
```

Pass measured resource peaks from the inference adapter using `--peak-ram-mb` and
`--peak-vram-mb`. The runner does not guess memory use. Sample throughput is derived from the sum of successful per-record inference latency
(serial throughput). Audio-seconds/second uses only records that contain both latency
and clip duration; unpaired measurements are not mixed.

## Interpretation and limitations

- p50/p95/p99 latency use linear interpolation over successful records with latency values.
- Macro-F1 averages class-wise F1 across labels observed in truth or predictions.
- Event false alarms/hour uses the complete duration sum from every negative record with both event flags. If any negative record lacks duration, the rate is unavailable rather than silently using a smaller denominator.
- Calibration metrics are unavailable unless probability outputs and calibration labels are added to a future input schema.
- The runner does not verify dataset rights or prove that a split is leakage-free; it records provenance references. Split manifests must be grouped by show, venue, session, performer/actor, and/or recording device, and should be independently audited for overlap.
- A benchmark result is meaningful only when the model adapter records its exact inference configuration, environment, and output file.
