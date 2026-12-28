# Next command-intent experiment

**Question** — Can the model distinguish complete commands from malformed requests while preserving the supplied values and declining live operations?

## Why this experiment

The Acer adapter requested clarification for 25 of 54 complete tool commands. All 16 correctly labeled clarification responses on malformed faders asked for a frequency. The pilot's training split taught missing inputs, while its validation split tested invalid values. The [candidate batch](../data/review/README.md) pairs valid and invalid fader prompts to address this gap.

## Proposed comparison

| Setting | Control | Candidate |
|---|---|---|
| Base | Qwen/Qwen3-0.6B at `c1899de289a04d12100db370d81485cdf75e47ca` | Same checkpoint |
| Training examples | Original 175 generated commands | Original 175 plus approved additions, up to 275 |
| Initial budget | 25 optimizer steps | 25 optimizer steps |
| Evaluation | Frozen 90 development rows and 12 separate safety prompts | Same requests and scoring |

Use fresh adapters and the same seed, initial weights, tokenizer, sequence limit, optimizer and decoding settings. Preserve the original adapter. Use a split-aware five-intent trainer with the [intent contract](command-intent-data-contract.md). The three-tool dataset in `data/sft_tools.jsonl` has a different output format and label space. This proposal does not change that pipeline.

1. Review candidate wording and labels with a theatre operator. Record exclusions. Keep wording families together and check for prompt overlap, including paraphrases, before freezing the new training manifest.
2. Track the examples each run actually sees. At a batch size of one with eight accumulation steps, 25 updates may cover only part of the expanded dataset. Compare at equal exposure as well as equal steps.
3. Record exact object match, action accuracy, complete tool values, unnecessary clarifications, relevance of correction text, invalid values, and inappropriate proposals per safety case. Report per-class counts and latency on each available machine.
4. Choose the next experiment using development results. Prioritize fewer needless questions without extra inappropriate proposals. A single safety failure still needs investigation. Retain deterministic checks for missing values, ranges and live requests.
5. The candidate design used validation findings. Reserve an independently authored and unseen operator set for the final assessment. Do not train on the 90 development rows, safety cases or public review examples.

No new training has been run for this proposal.
