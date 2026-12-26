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

The following pull requests were open when this file was last checked on 2026-12-26:

- [PR #17](https://github.com/Skepticxyz/theatre-audio-ai/pull/17) — plain-language documentation and repository onboarding.
- [PR #14](https://github.com/Skepticxyz/theatre-audio-ai/pull/14) — Dependabot update for `actions/checkout`.
- [PR #13](https://github.com/Skepticxyz/theatre-audio-ai/pull/13) — Dependabot update for `actions/setup-python`.
- [PR #11](https://github.com/Skepticxyz/theatre-audio-ai/pull/11) — production knowledge governance and synthetic workflow evaluations.
- [PR #10](https://github.com/Skepticxyz/theatre-audio-ai/pull/10) — temporal feedback screening.
- [PR #9](https://github.com/Skepticxyz/theatre-audio-ai/pull/9) — equipment capability and signal-flow validation.
- [PR #8](https://github.com/Skepticxyz/theatre-audio-ai/pull/8) — offline programme-audio diagnostics.
- [PR #7](https://github.com/Skepticxyz/theatre-audio-ai/pull/7) — hardware-aware training and safety evaluation assets.
- [PR #6](https://github.com/Skepticxyz/theatre-audio-ai/pull/6) — deterministic theatre-tool evaluation baseline.

The earlier security, benchmark, and project-registry pull requests #2, #3, and #4 are merged. The Supabase baseline migration introduced through PR #4 is already applied; do not reapply migration `20261225014409`.

- [Issue #5](https://github.com/Skepticxyz/theatre-audio-ai/issues/5) remains open: least-privilege server-side Supabase adapter for FastAPI. Its issue description records a previous warning about seven Vercel environment variables. The current Vercel Security Review lookup returned 404 during this documentation review, so that finding's current state is unverified. Keep the adapter disabled until the credential strategy is checked and a least-privilege design is reviewed. Do not use broad service-role credentials or change Production as part of this issue.

## Review and safety constraints

- No paid APIs or cloud GPU dependency without an explicit budget decision.
- Never fabricate a measurement or convert missing metrics into zero.
- Keep private audio, secrets, tokens, service-role keys, and restricted model/data artifacts out of Git.
- Preserve dataset provenance and rights status.
- Prevent train/validation/test leakage by grouping related shows, venues, sessions, performers, and devices.
- No autonomous cue firing or live hardware/MIDI transport.
- Preserve the repository's existing review and deployment controls.
