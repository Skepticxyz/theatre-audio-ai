# Coding Agent ↔ GitHub Handoff

This document defines how Coding Agent plans are tied to the actual Theatre Audio AI repository.

## Repository handoff contract

Every task brief must include:
- Repository: Skepticxyz/theatre-audio-ai
- GitHub issue number and URL.
- Exact feature branch and base branch.
- Relevant existing files, modules, tests, and current behavior discovered from GitHub.
- Platform and hardware constraints relevant to the task.
- Acceptance criteria, test commands, safety constraints, and explicit non-goals.

Coding Agent planning does not itself fetch repository contents, create branches, edit files, run tests, or persist project state. Those actions happen through the GitHub connector and the actual development environment. Never treat a generated generic plan as evidence that repository work was performed.

## Current benchmark implementation

- Issue: https://github.com/Skepticxyz/theatre-audio-ai/issues/3
- Pull request: https://github.com/Skepticxyz/theatre-audio-ai/pull/3
- Branch: `feature/model-benchmark-runner`
- Base: `main`
- Scope: offline evaluation of prediction JSONL produced by a separately configured inference adapter.
- Implementation: `theatre_ai/benchmark.py`, `scripts/benchmark.py`, `tests/test_benchmark.py`, and `docs/BENCHMARK_RUNNER.md`.
- CI: workflow run [51707816420](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/51707816420) completed successfully for the initial implementation and ran benchmark, core regression, and API test suites.
- Current state: PR #3 remains open and unmerged. A follow-up validation change rejects non-error prediction records with null labels and adds regression coverage; the follow-up push and pull-request CI runs 51717026199 and 51717031261 both completed successfully.

## Explicit scope boundary

The benchmark runner does not download, load, or execute a model. It does not create prediction files, run inference, train a model, recover local checkpoints, or generate benchmark scores. No model performance claim follows from the runner's tests passing. Model-specific inference adapters and measured prediction artifacts are separate work and remain deferred while the user's computer is unavailable.

## Completed implementation checkpoints

1. Inspected the repository files and existing test conventions.
2. Added metadata and prediction input validation, including immutable split-manifest references and optional group-leakage checks.
3. Added an offline CLI with dry-run support; it requires no GPU packages or model downloads.
4. Added environment capture, JSON run records, append-only CSV summaries, and prediction-file SHA-256 provenance.
5. Added tests for metadata validation, split leakage, classification/event/latency metrics, failed records, JSONL validation, artifact checksums, and CSV output.
6. Ran the repository's benchmark, core regression, and API test suites in GitHub Actions; the initial run completed successfully.
7. Opened PR #3 with scope, test evidence, and limitations.

## Current repository review items

- PR #2: https://github.com/Skepticxyz/theatre-audio-ai/pull/2 — OSC/chat parser security fixes; still open.
- PR #3: https://github.com/Skepticxyz/theatre-audio-ai/pull/3 — offline benchmark runner; still open.
- PR #4: https://github.com/Skepticxyz/theatre-audio-ai/pull/4 — project registry, integrations, model experiment protocol, and schema baseline; still open.
- The Supabase baseline migration in PR #4 is already applied to the existing project. Do not reapply it there.
- Coordinate PR #4 before PR #3's README links are merged, then update/rebase the benchmark branch against the new main to remove broken cross-PR references and resolve README overlap.

- Issue #5: https://github.com/Skepticxyz/theatre-audio-ai/issues/5 — least-privilege server-side Supabase adapter. Preview-only, read-only first; blocked on review of Vercel credential variables flagged `readable-secret`. Do not use broad service-role/secret keys or change Production.

## Review gates

- No paid APIs or cloud GPU dependency.
- Never fabricate a measurement or convert missing metrics into zero.
- Keep private audio, secrets, tokens, service-role keys, and restricted model/data artifacts out of Git.
- Preserve dataset provenance and rights status.
- Prevent train/validation/test leakage by grouping related shows, venues, sessions, performers, and devices.
- No autonomous cue firing or live hardware/MIDI transport.
- Do not merge or deploy to production without explicit user approval.
