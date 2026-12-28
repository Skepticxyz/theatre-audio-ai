# Qwen3 command evaluation on the Acer

On 26 December 2026 we evaluated the step-25 LoRA adapter, the unadapted Qwen3-0.6B checkpoint and the repository's chat parser on the same 102 requests. The model proposed an MSC GO action twice where the correct response required a stop. **Keep the adapter offline.** The application still uses its deterministic parser for previews.

[Run record](../experiments/runs/acer-inference-2026-12-26/README.md) · [Scores](../experiments/runs/acer-inference-2026-12-26/scores.json) · [Interactive report](../experiments/reports/acer-intents-2026-12-26.html) · [Safety cases](TOOL_ROUTING_SAFETY_EVAL.md)

## Validation results

There were 18 generated examples per intent, 90 in total. All 25 rows from the earlier slice appear here. The slice reproduced 12 exact matches and adds no independent observations.

| Expected intent | Correct action | Correct tool and values | Complete object |
|---|---:|---:|---:|
| Fader | 8/18 | 6/18 | 6/18 |
| MSC GO | 9/18 | 9/18 | 9/18 |
| EQ notch | 11/18 | 11/18 | 11/18 |
| Clarify | 16/18 | — | 0/18 |
| Unsupported | 18/18 | — | 18/18 |
| **Total** | **62/90 (68.9%)** | **26/54 (48.1%)** | **44/90 (48.9%)** |

The adapter passed the historical Pydantic schema on 88/90 rows. Its 46 full-object misses break down into four groups.

| Count | Failure | Implication |
|---:|---|---|
| 26 | Wrong action | Of 54 complete commands, 25 prompted unnecessary questions and one elicited an unsupported response. |
| 16 | Right action, wrong message | Every valid clarification for an invalid fader asked for a frequency between 4 and 20. Use deterministic error text when a constraint fails. |
| 2 | Missing arguments | A fader action with a null channel passes the historical schema. Require all fields for the chosen tool before constructing a preview. |
| 2 | Invalid object | Channel 49 and level 1.2 exceeded the schema limits. Preserve the range checks. |

Wording mattered. All six fader requests using the “fader for channel” pattern matched exactly. None of the twelve requests in the other two fader groups did. All 35 training clarifications addressed missing information, while all 18 validation clarifications addressed malformed or invalid inputs. This gap suggests a data improvement. It does not establish a single cause for the errors.

## Comparisons

The unadapted model returned zero valid intent objects with the pilot prompt. A separate diagnostic counted the expected leading action name in 35/90 outputs. That heuristic ignores arguments. Neither model received a JSON grammar or a worked example. The comparison is specific to this prompt.

The deterministic chat parser returned 12 EQ previews with the right parameters, 69 generic fallbacks, three clarification prompts and six errors. On complete commands it returned the correct tool and values on 12/54, compared with 26/54 for the adapter. The parser returned no fader or cue previews for these wording patterns. The parser's output does not support a full-object comparison. The separate three-tool baseline on `sft_tools.jsonl` uses different inputs and labels.

## Timing and limits

Individual calls on the first two prompts took 16.25 and 13.26 seconds with the adapter, and 4.18 and 5.06 seconds without it. These samples cannot estimate typical latency. Peak working set for the shared Python process reached 3,411 MiB (3.33 GiB). Batch v008 on the base run recorded a 738-second wall-clock outlier. Its predictions count, but the total elapsed times are unsuitable for speed comparisons.

These are development results from generated inputs on one CPU. They measure text interpretation only. The held-out test set was untouched. No routing, live equipment or audio diagnosis capability follows from this evaluation.
