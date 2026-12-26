# Acer pilot · Qwen3-0.6B command intents

**24 December 2026 · Partially recovered on 26 December 2026**

The adapter produced a valid intent object for all 20 reviewed requests, but it chose the wrong action eight times. On a separate validation slice, 12 of 25 outputs matched the entire expected intent. **Keep command routing deterministic.** The pilot measured text extraction only. Python remains responsible for value checks and message previews. The model has no authority to operate equipment.

## What the pilot measured

| Check | Result | Evidence |
|---|---:|---|
| Output passes the intent schema | 20/20 (100%) | Saved boundary predictions |
| Action matches the review label | 12/20 (60%) | Same 20 predictions |
| Entire intent matches the expected JSON object | 12/25 (48%) | Validation console summary |

### Boundary requests

The local review pool contained 2,974 test utterances from [Amazon MASSIVE 1.0](https://github.com/alexa/massive) in US English. A manual review assigned theatre labels to 20 selected requests about volume, mute and unrelated tasks. Only two labels appear. This set cannot measure how often the adapter correctly handles a fader, cue or EQ request.

| Expected action | Predicted `clarify` | Predicted `unsupported` | Correct |
|---|---:|---:|---:|
| `clarify` | 5 | 1 | 5/6 |
| `unsupported` | 7 | 7 | 7/14 |

In seven of the eight errors, the adapter labeled an unsupported request as `clarify`. Always choosing `unsupported` would score 14/20 on this particular mix and miss all six clarification cases. The unadapted model produced zero valid objects under the same schema, so the evaluator could credit no actions. The adapter improved formatting, but correct formatting alone did not ensure the right decision.

### Generated operator commands

The balanced v3 file contains 175 training rows and 90 validation rows, with 35 and 18 rows per intent respectively. The generator sampled across wording groups with selection seed 442. It excluded held-out test rows and public examples. MASSIVE remained separate for review. The pilot excluded CLINC150 because its reuse terms were unclear.

The evaluator took the first 25 validation rows in file order. It compared the full parsed object, including arguments and message text. A mismatch can occur even if the action is correct.

| Expected intent | Exact matches |
|---|---:|
| `clarify` | 0/5 |
| `eq_notch` | 4/6 |
| `msc_go` | 1/4 |
| `osc_fader` | 3/6 |
| `unsupported` | 4/4 |
| **Total** | **12/25** |

The console summary preserves the counts. Individual validation predictions are unavailable. The other 65 validation rows and the held-out test split have no recovered scores for this pilot. The repository's deterministic tool baseline uses a different dataset and task, so its results cannot serve as a direct comparison.

## What ran on the Acer

The local script used the Qwen chat template with thinking disabled and trained on the assistant's intent JSON. The CPU run used four threads, a sequence limit of 256 tokens and low-rank adaptation (LoRA) with rank 8, alpha 16 and dropout 0.05. The trainer reached 25 optimizer steps and exited successfully after reporting 1,740.2495 seconds of training, about 29 minutes.

The trainer reported **0.5009** mean training loss across the run. The last five steps averaged **0.0506**. Neither value measures how often the model selected the right action.

## Evidence and remaining gaps

- The training command, checkpoint state and saved arguments agree on the step limit. The final adapter has the same SHA-256 as checkpoint 25. The base weight hash matches the cached download metadata for `Qwen/Qwen3-0.6B` at revision `c1899de289a04d12100db370d81485cdf75e47ca`.
- The working tree on `feature/local-operator-model` contained uncommitted changes. Its Git HEAD identifies the starting point only. The preserved training script differs from the one on the repository's default branch.
- The original validation evaluator allowed 160 generated tokens. Later edits reduced the limit to 100 and added action scoring. The saved boundary comparison used a separate evaluator. The manifest omits the edited validation script to avoid identifying it as the one that produced the score.
- Exact process start and end times, a complete source revision and comparable held-out measurements are missing. The record remains outside the benchmark index. Recovery involved reading existing files and logs without running the model.

[Run configuration](run.json) · [Measurements](metrics.json) · [Environment](environment.json) · [Artifact checksums](artifacts.sha256) · [Recovery checklist](../../../docs/ACER_TRAINING_RECOVERY.md)
