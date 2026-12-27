# Coding Agent ↔ GitHub Handoff

This document defines how task plans are connected to the actual Theatre Audio AI repository.

## Repository handoff contract

Every task brief should include:
- Repository: `Skepticxyz/theatre-audio-ai`
- GitHub issue number and URL, if one exists.
- Exact feature branch and base branch.
- Relevant existing files, modules, tests, and current behavior verified from GitHub.
- Platform and hardware constraints relevant to the task.
- Acceptance criteria, test commands, safety constraints, and explicit non-goals.

Coding Agent planning does not itself fetch repository contents, create branches, edit files, run tests, or persist project state. Those actions must be performed through the appropriate repository and development tools. Never treat a generated generic plan as evidence that repository work was performed.

## Current benchmark implementation

- Original issue: https://github.com/Skepticxyz/theatre-audio-ai/issues/3
- Implementation PR: https://github.com/Skepticxyz/theatre-audio-ai/pull/3 (**merged 2026-12-25**)
- Original branch: `feature/model-benchmark-runner`
- Scope: offline evaluation of prediction JSONL produced by a separately configured inference adapter.
- Implementation: `theatre_ai/benchmark.py`, `scripts/benchmark.py`, `tests/test_benchmark.py`, and `docs/BENCHMARK_RUNNER.md`.
- CI: the initial workflow run [51707816420](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/51707816420) completed successfully. Follow-up validation runs [51717026199](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/51717026199) and [51717031261](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/51717031261) also completed successfully.

## Explicit scope boundary

The benchmark runner does not download, load, or execute a model. It does not create prediction files, run inference, train a model, recover local checkpoints, or generate benchmark scores. No model performance claim follows from the runner's tests passing. Model-specific inference adapters and measured prediction artifacts are separate work.

## Completed implementation checkpoints

1. Inspected the repository files and existing test conventions.
2. Added metadata and prediction input validation, including immutable split-manifest references and optional group-leakage checks.
3. Added an offline CLI with dry-run support; it requires no GPU packages or model downloads.
4. Added environment capture, JSON run records, append-only CSV summaries, and prediction-file SHA-256 provenance.
5. Added tests for metadata validation, split leakage, classification/event/latency metrics, failed records, JSONL validation, artifact checksums, and CSV output.
6. Ran the benchmark, core regression, and API test suites in GitHub Actions.
7. Merged the implementation through PR #3 on 2026-12-25.

## Current repository review items

Review snapshot on 2026-12-27 UTC against [main at ffda987](https://github.com/Skepticxyz/theatre-audio-ai/tree/ffda987). Earlier PRs #6–11, #13, #14 and #17 have merged. PRs #22–26 added the v2 decision contract, tokenizer, loader, Trainer checks and separate flashcard evidence. Follow the [v2 training-readiness guide](TRAINER_V2_INTEGRATION.md) for current gates.

| Item and reviewed head | Recommendation | Rationale and next work |
|---|---|---|
| [#18](https://github.com/Skepticxyz/theatre-audio-ai/pull/18) · `bc1c241` | Close as superseded for v2 | Conflicts in the test workflow, README and experiment protocol. Its three-tool TRL path uses stratified rows instead of the reviewed family manifest. The four stub-tokenizer tests passed, but an invented example rendered with the real pinned tokenizer contained a tool-call wrapper that the PR's hand-built completion omitted. V2 expects a plain nine-action decision object. Preserve any useful legacy research separately. |
| [#19](https://github.com/Skepticxyz/theatre-audio-ai/pull/19) · `096de28` | Revise the historical record | Reconcile the changelog, experiment protocol and tracker README with #26. The Acer five-intent pilot and educational flashcards are distinct. Four artifact digests in the run record agree with its checksum index. The original private files were unavailable for this review. Retain the partial-recovery label, missing revision, missing timestamps and unverified dataset rights. |
| [#20](https://github.com/Skepticxyz/theatre-audio-ai/pull/20) · `8859590` | Revise as a frozen evaluation archive | No text conflict. All four published file digests matched. Offline rescoring reproduced the saved scores, including two MSC GO proposals across 12 safety prompts. The earlier 25-row slice is part of the 90 validation rows. Keep all of them out of training. Test the scorer, verify the archive before scoring, and keep its permissive five-intent schema separate from v2. No model was rerun. |
| [#21](https://github.com/Skepticxyz/theatre-audio-ai/pull/21) · `4952bd4` | Revise as review-only material | No text conflict. Seed 446 reproduced the file byte-for-byte with 100 candidates in 16 groups. No normalized prompt matched #20's 102 inputs. Semantic overlap remains unverified. The loader correctly rejects the legacy messages. Preserve the original, separate live refusals from unsupported cases, remove default device assumptions and submit newly authored v2 targets for qualified review. |
| [Issue #5](https://github.com/Skepticxyz/theatre-audio-ai/issues/5) | Keep open and gated | The optional Supabase registry adapter is independent of local v2 checks. Review the seven previously flagged Vercel variables before any connection. Their current status is unverified. Specify narrow read-only grants or authenticated RLS, named columns, parameterized queries, timeouts, row limits, fail-closed tests and safe logging. Leave SQLite sessions and production untouched. Do not reapply migration `20261225014409`. |

The [#19 scan](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52000347790) flagged six high-entropy hex fields in `run.json`. The [#20 scan](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52000352989) flagged 15 in `manifest.json`. The affected fields hold revision identifiers and checksums. Verify each against its source and use a dedicated digest manifest with named references, as in [#26](https://github.com/Skepticxyz/theatre-audio-ai/pull/26). Preserve the scanner and its existing exclusions.

## Review and safety constraints

- No paid APIs or cloud GPU dependency without an explicit budget decision.
- Never fabricate a measurement or convert missing metrics into zero.
- Keep private audio, secrets, tokens, service-role keys, and restricted model/data artifacts out of Git.
- Preserve dataset provenance and rights status.
- Prevent train/validation/test leakage by grouping related shows, venues, sessions, performers, and devices.
- No autonomous cue firing or live hardware/MIDI transport.
- Preserve the repository's existing review and deployment controls.
