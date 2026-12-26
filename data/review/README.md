# Five-intent operator examples for review

[Batch v1](intent-candidates-v1.jsonl) contains 100 synthetic proposals for the Acer [command-intent contract](../../docs/command-intent-data-contract.md). The examples were generated locally from hand-written templates with seed 446. No operator logs, public utterances or test rows were imported.

**Review status** — Initial review covered the prompt groups, class counts and target construction. Operator review is pending. These rows carry `split="candidate"` and live outside the default training file. That tag is descriptive. The general training script makes its own splits if explicitly given a file, so do not point it at this batch.

| Target | Rows | What to review |
|---|---:|---|
| `osc_fader` | 20 | Four wording families cover normalized levels including 0 and 1. Confirm that “strip” and “fader number” clearly refer to the channel in this context. |
| `clarify` | 20 | Matched fader prompts contain four invalid channels, eight out-of-range levels and eight malformed numbers. Check the correction text and absence of guessed values. |
| `msc_go` | 20 | Explicit preview requests vary device and cue order. Preserve decimal cue identifiers as strings. |
| `eq_notch` | 20 | Frequency, gain and Q appear in different orders. Confirm the signs, units and values. |
| `unsupported` | 20 | Check live operation requests, unsupported devices, destructive operations and unrelated tasks. |

The same fader wording appears in valid and invalid pairs. Keep each group together. The pilot's five labels collapse some distinctions in the repository safety policy. In particular, an unsupported label cannot encode a separate confirmation step. The safety set remains evaluation-only.

To recreate the batch in an unused file from the repository root, run `python scripts/make_intent_candidates.py --out ../intent-candidates-v1.jsonl`. The generator uses the standard library. See the [next training plan](../../docs/TRAINING_ROADMAP.md) for evaluation and split handling.
