# Theatre Audio AI — Project Registry

Last verified: 2026-12-26

## Canonical project identity

- Repository: https://github.com/Skepticxyz/theatre-audio-ai
- Default branch: main
- Supabase project: theatre-audio-ai (ywwvuawlqjmugbxvmnkz, us-east-1, PostgreSQL 17)
- Vercel project: theatre-audio-ai-sandbox
- Figma file: https://www.figma.com/design/POhmR4Wpikh4rWRD1N143S
- Research workspace: Undermind project “Theatre Audio AI” (5fae9845-a659-4554-acf7-6f00ee47f932)

## Product mission

Build a zero-cost-first, local-first, domain-specific assistant for live-theatre audio work. The system should help operators research equipment, reason about acoustics, inspect audio, organize datasets and model experiments, and prepare validated show-control data.

The intended users include theatre sound professionals, developers, students, educators, and collaborators. The product should explain specialist workflows clearly without hiding technical detail from developers.

## License status

The public repository currently has no `LICENSE` file. Do not describe the code as open-source or assume reuse/redistribution rights until the repository owner selects and adds a license. Third-party models, datasets, recordings, and research assets require separate license and rights checks.

## Platform and hardware targets

- Product target: desktop computers only for the current scope.
- Supported development targets: macOS Apple Silicon and x86-based desktop systems.
- iOS and Android applications are not current product targets. Do not describe phones or tablets as supported product clients.
- Apple Silicon test target: M4 MacBook Pro, 16 GB unified memory.
- x86/Windows test target: Ryzen 5 2600, 16 GB DDR4-3133, NVIDIA GTX 1660 6 GB.

## Non-negotiable operating constraints

1. Zero-cost-first. No paid cloud GPU or paid API is a runtime dependency. Disclose and obtain approval before any paid service.
2. No autonomous cue firing, live audio/network transport, or MIDI hardware control.
3. OSC and MIDI Show Control output remains a preview until separately validated and explicitly approved by an operator.
4. Deterministic application code owns acoustic calculations, equipment limits, protocol serialization, validation, and safety decisions.
5. A model may assist with explanations and suggestions but cannot bypass deterministic validation or operator confirmation.
6. Dataset and model use requires documented provenance, license, and applicable recording/performer rights.
7. Never represent synthetic data, unverified claims, or unrun experiments as measured facts.

## Workstreams

| Workstream | Scope | Current record |
|---|---|---|
| Prototype and deterministic engine | Desktop browser app, FastAPI backend, acoustic calculations, OSC/MSC previews, session export | Existing implementation in repository |
| Model research and selection | Open-weight language/audio models and local inference | Research candidates identified; no winner validated |
| Dataset governance | Rights, provenance, labels, leakage-resistant splits | Registry schema exists; records still require verification |
| Training and adaptation | Optional LoRA/SFT experiments | Optional training script exists; run success does not prove model quality |
| Evaluation and benchmarks | Reproducible quality, latency, memory, throughput, safety metrics | Tracking templates added; baseline measurements pending |
| Product UX | Desktop workflows for theatre audio operators and production teams | Figma file created; canvas still needs screens |

## Repository map

- app/, theatre_ai/: application and domain implementation (inspect current tree before changing).
- tests/: regression and API tests.
- scripts/train_lora.py: optional LoRA supervised fine-tuning entry point.
- docs/MODEL_CANDIDATES.md: provisional, unapproved model research shortlist.
- [Acer training recovery](ACER_TRAINING_RECOVERY.md) documents the preserved Qwen3-0.6B pilot and remaining evidence gaps.
- data/tool_routing_safety.jsonl: synthetic evaluation-only ambiguity/refusal cases.
- data/: dataset-related assets; do not commit restricted audio or private recordings.
- docs/: research notes, integration contract, project registry, experiment protocol, and user-facing guides.
- supabase/migrations/: version-controlled database schema history.

## Canonical ownership

| Artifact | Source of truth |
|---|---|
| Application code, tests, issues, pull requests, CI | GitHub |
| Database schema and migration history | GitHub SQL migrations, reconciled with Supabase migration history |
| Live project registry and connector status | Supabase |
| Product screens and design system | Figma |
| Scholarly research and cited research notes | Undermind |
| External documentation and source research | Firecrawl |
| Deployment configuration and preview deployments | Vercel |
| Multi-step code task plans | Coding Agent, grounded in a specific GitHub issue/branch/PR |

## Change control

- Work on feature branches; do not commit directly to main.
- Open a pull request for each coherent change.
- Link PRs to issues when the change has a tracked issue.
- Include tests, migration notes, and operator-safety implications in PR descriptions.
- Do not merge or deploy without explicit user approval.
