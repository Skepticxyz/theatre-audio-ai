# Changelog

This is a student-led, local-first research prototype to support theatre sound engineers, not to replace them or control live shows. Entries describe verified changes, not announcements of product readiness. No project license has been selected; see the [README](README.md).

## Unreleased — 2026-12-27 (UTC)

### Qwen3 v2 CPU verification

- [PR #27](https://github.com/Skepticxyz/theatre-audio-ai/pull/27) fixes the [zero-job failure on main](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52046434318). Two `run` values quoted only the executable path. Literal YAML blocks keep each whole command together. The general test job now parses the dedicated workflow independently.
- The [first repaired run](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52054059204) passed on Linux x86-64, macOS arm64 and Windows x64 at `0e2bd48`. Each ran 18 data checks and 11 Trainer/PEFT checks. A follow-up adds a separate regression for special tokens in prompts and targets. The [tokenizer smoke](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52054059346) passed 11 fixtures across all nine decisions. The [general tests](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52054059190) and [security regression](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52054059171) also passed.
- Locked the CPU wheel hashes, updated Torch and setuptools, added a release audit, and checked the five public tokenizer files against SHA-256 before loading. The loader now distinguishes examples from batches. Both entry points identify the dataset, manifest and holdout index by hash.
- Verified exact JSON and EOS supervision, padding, disjoint fixture families and Trainer membership. A tiny local PEFT probe verified LoRA placement and frozen base parameters. **Zero optimizer steps.** No model quality measurement, training approval or promotion. See [readiness and five priorities](docs/TRAINER_V2_INTEGRATION.md) and [outstanding work](docs/CODING_AGENT_WORKFLOW.md#current-repository-review-items).

## Unreleased — 2026-12-26 (ET)

### Evidence and progress

| Improvement | Evidence | Why it matters |
|---|---|---|
| Offline decision safety boundary | [PR #22](https://github.com/Skepticxyz/theatre-audio-ai/pull/22), merged | Nine decision categories; independently validated JSON and offline notes; no live transport and no model-generated prose trusted. |
| Real Qwen tokenizer | [PR #23](https://github.com/Skepticxyz/theatre-audio-ai/pull/23), merged; 11 fixtures cover all nine categories | Verifies the exact model chat template, JSON answer/stop boundary and prompt/padding masks without model weights. |
| Reviewed-data loader | [PR #24](https://github.com/Skepticxyz/theatre-audio-ai/pull/24), merged | Versioned hash manifests, family-disjoint split, held-out identities, fail-closed validation and completion-only CPU batches. |
| Trainer integration | [PR #25](https://github.com/Skepticxyz/theatre-audio-ai/pull/25), merged; 35 private examples passed dry-run (25 train-side, 10 validation-side), zero optimizer steps | Exercises actual Transformers Trainer dataloaders without loading pretrained weights or training. |
| Independent educational LoRA | [Experiment summary](experiments/runs/qwen3-audio-flashcards-independent-20261226/notes.md) | 48 synthetic flashcard training examples; 24 optimizer steps; strict test matches **1/24→10/24**. Promising small exercise, **not viable production performance**. No safety/technical reliability claim and no adapter integration. |

A separate private candidate pool has 65 schema-checked synthetic examples (proposed 50 training / 15 validation) with approvals and specialist gates tracked. It is not an approved training dataset and does not include the held-out test questions. No raw rows from that pool or production recordings are included in this update.

### Checks and open limitations

- Main at `e847e0e2e731d381d9fbde09569e5756b8986e9c`: [general tests](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52033776982) and [security regression](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52033777026) passed. CodeQL checks succeeded. The [dedicated Qwen pipeline workflow](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52033775783) failed before launching a job; exact initialization cause remains unconfirmed. This is separate from the successful local dry run.
- Actual v2 PEFT optimization path, exact training approvals, independent semantic leakage audit and fixed safety evaluations remain open. The historical unsafe-response baseline was 2/12; no new safety score has been measured by the flashcard experiment.
- The legacy parser and offline application safety boundaries remain unchanged. No working LLM is integrated into the application and no live connection is permitted.

### Next steps for contributors and future supporters

- Fix dedicated CI initialization and demonstrate reproducible checks; implement a gated real LoRA path with pinned dependencies and approved synthetic rows.
- Add reviewed examples and independent tests for routing, acoustic evidence, ambiguous requests, safe refusals and useful offline suggestions. Do not publish rights-unverified show files or audio; cite references rather than copying manuals.
- [Stage hardware and data scaling](docs/TRAINING_HARDWARE_AND_SCALE.md): owner target 50,000–100,000 curated examples over time, gated by quality, cost and held-out performance. Start with available hardware and much smaller pilots.
- **Sponsor outreach is deferred.** The currently measured 10/24 result is explicitly not sponsor-ready evidence of a reliable product. Future support could include mentorship, supervised offline pilots and compute assistance after meaningful validation. See [contributing](CONTRIBUTING.md); no financial commitment or affiliation is implied.
