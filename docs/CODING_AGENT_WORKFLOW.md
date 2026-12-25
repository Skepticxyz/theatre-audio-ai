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

## Current benchmark implementation task

- Issue: https://github.com/Skepticxyz/theatre-audio-ai/issues/3
- Branch: feature/model-benchmark-runner
- Base: main
- Scope: reproducible CLI benchmark runner and experiment metadata/results serialization.
- Existing files inspected:
  - app/main.py
  - app/static/app.js, app/static/index.html, app/static/styles.css
  - theatre_ai/evalkit.py
  - theatre_ai/evaluation.py
  - scripts/train_lora.py
  - tests/test_all.py
  - tests/test_api.py
  - tests/test_research_inference.py
  - data/sft_tools.jsonl
  - data/feedback_scenarios.jsonl
  - tests/fixtures/wav/
- Current state: issue and branch exist; implementation has not started.

## Implementation checkpoints

1. Re-read the current branch tree and inspect the actual evaluation modules and tests before editing.
2. Reuse the repository's existing conventions; add validated run metadata and metrics schemas.
3. Implement a CLI with help and dry-run/schema-validation modes that do not require GPU packages or model downloads.
4. Add environment capture, JSON run records, append-only CSV summary, and artifact checksums.
5. Add tests for valid metadata, invalid input, null metrics, run status transitions, and stable serialization.
6. Run the exact repository test commands and new tests; record actual output and environment.
7. Open a PR from feature/model-benchmark-runner; link issue #3 and include changed files, test results, safety review, and example output.

## Review gates

- No paid APIs or cloud GPU dependency.
- Never fabricate a measurement or convert missing metrics into zero.
- Keep private audio, secrets, tokens, service-role keys, and restricted model/data artifacts out of Git.
- Preserve dataset provenance and rights status.
- Prevent train/validation/test leakage by grouping related shows, venues, sessions, performers, and devices.
- No autonomous cue firing or live hardware/MIDI transport.
- Do not merge without explicit approval.
