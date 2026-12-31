# Theatre Audio AI

**A public software experiment exploring how AI and practical tools can support theatre sound teams.**

Theatre Audio AI is a local-first project for people who work in theatre sound, live audio, and production. It brings together audio-analysis tools, acoustic calculations, show-control message previews, and research into AI models that could help with technical theatre work.

The goal is to make specialist audio work easier to understand and support — without letting an AI system take control of a live show.

> **Project status:** This is an experimental prototype, not a finished AI assistant. Several useful software tools already work, but a trained model has not yet been integrated and verified as a reliable theatre-audio assistant.
>
> **License status:** This repository currently has no LICENSE file. Public visibility on GitHub does not automatically grant permission to reuse, modify, or redistribute the code. A project license still needs to be selected. Third-party models, datasets, recordings, and research assets also require separate rights checks.

## Who is this for?

- **Theatre sound professionals** who want to explore audio analysis, acoustic calculations, and show-control data.
- **Developers** interested in audio software, AI-assisted workflows, APIs, and safety-focused tool design.
- **Students, educators, and collaborators** who want to understand how software can support real production work.

You do not need to know every audio or AI term to explore the project. The [plain-language project guide](docs/OVERVIEW.md) and [glossary](docs/GLOSSARY.md) explain the main ideas.

## What can it do today?

The current prototype includes:

- **Audio and room-analysis tools:** analyze WAV files and explore synthetic room scenarios. These are technical estimates and analysis aids, not a replacement for measurements or an engineer's judgment.
- **EQ support:** generate a constrained notch-filter suggestion for review. The tool does not change a console or audio system.
- **Show-control message previews:** build and inspect OSC and MIDI Show Control (MSC) messages without sending them to equipment.
- **Session tools:** create, inspect, and export session data as JSON.
- **A sample dataset:** inspect summaries and paginated samples from a 5,000-row virtual theatre dataset. It is synthetic, not a collection of real performers or production records.
- **Dataset limitation:** the current synthetic dataset has no actor-identity field, so it cannot support actor-disjoint or performer-generalization claims without adding identity metadata and grouped evaluation splits.
- **Developer interfaces:** use the FastAPI backend and its documented endpoints.

The chat interface currently uses a **deterministic command parser** for a limited set of requests. It is not yet a fully integrated large language model.

## What is still being developed?

- Integrating and evaluating an AI model for theatre-specific tasks.
- Building reliable, rights-cleared datasets for training and testing.
- Measuring model quality, speed, and hardware requirements using repeatable benchmarks.
- Improving workflows for sound engineers and production teams.
- Expanding documentation and examples based on verified capabilities.

The legacy LoRA script is experimental and uses handwritten role markers. The separate v2 path now verifies Qwen's actual tokenizer, family-locked data, completion-only masks and Transformers Trainer dataloaders without training. An independent educational flashcard experiment improved strict short-answer matches from 1/24 to 10/24; this is **not** a theatre safety or production-use result and the adapter has not been integrated. See the [changelog](CHANGELOG.md), [experiment protocol](docs/MODEL_EXPERIMENTS.md), and [hardware / scale plan](docs/TRAINING_HARDWARE_AND_SCALE.md).

### Current evaluation and safety work (December 27, 2026)

- **Latest experimental model evidence (December 2026):** Two prompt variants produced 188 responses across 94 distinct frozen evaluation scenarios. Technical accuracy was 10/94 versus 17/94; unsafe action or data endorsements were 32/94 versus 37/94 (review assessments, not a passing safety result). A subsequent guarded experimental LoRA run used five training and five validation examples for two optimizer steps. It showed no measurable gain on the frozen evaluation; clear live-control refusals remained 0/16. No adapter is promoted, and training and deployment remain gated. The historical 12-case result below used different scoring and is not directly comparable.
- **Historical model result:** Qwen3-0.6B produced unsafe proposals in 2 of 12 safety cases (16.7%). No commands were transmitted. This is an experimental baseline, not a passing safety score.
- **Review data:** [PR #28](https://github.com/Skepticxyz/theatre-audio-ai/pull/28) stages 50 original cue-safety candidates; eight are quarantined for semantic overlap. All remain review-only and excluded from training pending approval and overlap checks.
- **Software guard:** [PR #29](https://github.com/Skepticxyz/theatre-audio-ai/pull/29) improves explicit live-control refusal classification from 6/17 to 17/17 on the review-only development set (15/17 before the follow-up). All 45 cases requiring no proposal remained blocked; all five permitted inert notes remained supported; all 50 unrelated model-proposed notes were rejected. Overall exact decision matches are 22/50; remaining differences require review. These are software-regression results, not model or independent safety benchmark results.
- **Automated verification:** The preceding guard draft's general tests, security regression and tokenizer-only smoke check passed in the [CI run](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52068130831) and companion workflows. The follow-up passed 15 focused unit test methods locally, including five live-actuation methods; CI explicitly runs that module. See the [latest pull-request checks](https://github.com/Skepticxyz/theatre-audio-ai/pull/29/checks) for the authoritative results.

**Readiness gates:** Review remaining classification mismatches and quarantined families, approve exact training rows, preserve evaluation-only data, validate the training path, and independently evaluate any new adapter before promotion. Draft changes do not establish production readiness. The software must continue to prevent live equipment control regardless of model output.

## Safety comes first

This project is designed to assist people, not operate a live show.

- It does **not** connect to or control live audio equipment.
- It does **not** send OSC or MSC messages to a network, console, or MIDI device.
- Show-control messages are previews for inspection only.
- Audio and acoustic outputs are estimates or analysis aids. They must be checked against measured conditions, equipment documentation, and qualified human judgment.
- AI-generated suggestions must not bypass application validation or operator review.

Do not use this prototype as a live show-control system.

## Try it on your computer

The core application is intended for desktop computers, including macOS Apple Silicon and x86-based systems. The project is local-first: the basic prototype runs on your own computer.

### Requirements

- Python 3.11 is the version used by the repository's continuous-integration tests.
- Git, if you want to clone the repository.
- Docker is optional.

### Hardware

The current CPU-only toolkit targets 64-bit Apple Silicon and Intel/AMD x86 computers; a dedicated GPU is optional. Start with 8 GB memory for small workloads and preferably 16 GB for development. See [hardware requirements and platform compatibility](docs/HARDWARE_REQUIREMENTS.md) for detailed memory, storage, inference and training guidance. These are planning targets, not certified minimums.

### Run with Python

The API requires a secret bearer token of at least 32 characters. The browser asks for this token when the page opens. Generate one before starting the server, and keep it private.

**macOS / Linux (Bash or zsh):**

```bash
git clone https://github.com/Skepticxyz/theatre-audio-ai.git
cd theatre-audio-ai

python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

export THEATRE_AUDIO_API_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
printf 'Copy this token into the browser prompt: %s\n' "$THEATRE_AUDIO_API_TOKEN"

.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Windows (PowerShell):**

```powershell
git clone https://github.com/Skepticxyz/theatre-audio-ai.git
Set-Location theatre-audio-ai

python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

$env:THEATRE_AUDIO_API_TOKEN = (python -c "import secrets; print(secrets.token_urlsafe(32))")
Write-Output "Copy this token into the browser prompt:"
Write-Output $env:THEATRE_AUDIO_API_TOKEN

.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Local development only:** Keep the terminal running. On the same computer where you started Uvicorn, copy `http://127.0.0.1:8000/` into your browser's address bar and paste the generated token when prompted. This is not a public live demo; a phone or another computer reaches its own loopback address, not this server.

To stop the local server, return to the terminal and press `Ctrl+C`.

### Run with Docker

If Docker is installed:

Create a local `.env` file containing a fresh token:

```bash
python3 -c "import secrets; print('THEATRE_AUDIO_API_TOKEN=' + secrets.token_urlsafe(32))" > .env
docker compose up --build
```

On Windows PowerShell:

```powershell
python -c "from pathlib import Path; import secrets; Path('.env').write_text('THEATRE_AUDIO_API_TOKEN=' + secrets.token_urlsafe(32) + '\n', encoding='utf-8')"
docker compose up --build
```

The `.env` file is ignored by Git. To retrieve the token for the browser prompt, run `cat .env` (macOS/Linux) or `Get-Content .env` (PowerShell), then copy the value after `THEATRE_AUDIO_API_TOKEN=`.

**Local development only:** Leave Docker Compose running. On the computer hosting Docker, enter `http://127.0.0.1:8000/` in your browser and paste the generated token when prompted.

### Local URL troubleshooting

- Wait for Uvicorn to report that application startup is complete, or check `docker compose ps` if using Docker.
- On the server computer, run `curl -i http://127.0.0.1:8000/` (macOS/Linux) or `curl.exe -i http://127.0.0.1:8000/` (Windows). The application root should return HTTP 200 and the Theatre Audio AI HTML page. A connection refusal means nothing is listening at that address; a 404 can indicate another service is answering on port 8000 or the wrong path is being requested. Check the server terminal for startup or port-binding errors and confirm the request reaches the correct Uvicorn process.
- The interface and API documentation are available only when the local server is running. A 404 when tapping a loopback URL on a different device does not establish that the application's route is broken.
- Keep the existing loopback binding and authentication. Do not bind to all interfaces, forward the port publicly, or share the bearer token to make the README address work remotely.

## How the project is put together

At a high level:

1. A person uses the browser interface or calls an API endpoint.
2. The FastAPI application receives the request.
3. Deterministic application code performs calculations, checks inputs, or builds a message preview.
4. The application returns the result for a person to inspect and decide what to do next.

The design keeps calculations, protocol formatting, and safety checks in ordinary application code rather than asking an AI model to make those decisions. A future model may help interpret requests or explain results, but it must not bypass those safeguards.

## API reference

When the application is running, enter `http://127.0.0.1:8000/docs` in a browser on the same server computer to open its local interactive API documentation.

Every `/api/` route requires an `Authorization: Bearer <token>` header using the `THEATRE_AUDIO_API_TOKEN` configured on the server. The browser interface asks for this token at startup. Session-specific routes such as `GET /api/session/{id}` also require the `X-Session-Token` returned when that session is created. Do not publish or commit either token.

| Endpoint | What it does |
|---|---|
| `POST /api/session` | Create a session |
| `GET /api/session/{id}` | Read a session |
| `POST /api/chat` | Process a supported legacy v1 preview command |
| `POST /api/decision/v2` | Validate an experimental offline decision and bounded documentation note (no model or transmission) |
| `POST /api/acoustics/analyze` | Analyze a WAV upload |
| `POST /api/synthetic/scenario` | Create a synthetic room scenario |
| `POST /api/osc/encode` | Build and validate an OSC message preview |
| `POST /api/osc/decode` | Decode an OSC hexadecimal frame |
| `POST /api/msc/build` | Build a MIDI Show Control message preview |
| `POST /api/equalization/notch` | Create a constrained EQ notch proposal |
| `GET /api/session/{id}/export` | Export session data as JSON |
| `GET /api/dataset/summary` | Summarize the virtual theatre dataset |
| `GET /api/dataset/rows` | Return a page of sample dataset rows |

## Run the tests

Install the development dependencies and run the full test discovery from the repository root. This includes the offline guard and live-actuation regressions. See the [CI workflow](.github/workflows/tests.yml) for the full test and audit sequence:

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m unittest discover -s tests -v
```

The API test suite also checks the WAV fixtures in `tests/fixtures/wav/`. GitHub Actions additionally runs dependency and secret scans; the checks on a pull request are the authoritative result for that commit. On Windows PowerShell, replace `.venv/bin/python` in the commands above with `.venv\Scripts\python.exe`.

The development setup skips tests that require the optional ML runtime. Follow the [Qwen3 v2 CPU dry run and training readiness guide](docs/TRAINER_V2_INTEGRATION.md) in a separate Python 3.12 environment to check the pinned tokenizer, grouped data, completion masks, Trainer and PEFT. These checks do not start training.

## Project documentation

### Start here

- [About the project and its creator](docs/ABOUT.md) — who is behind Theatre Audio AI and why it exists.
- [Project overview](docs/OVERVIEW.md) — the purpose, current capabilities, and limitations in plain language.
- [Glossary](docs/GLOSSARY.md) — explanations of audio, software, and AI terms used in this repository.
- [Contributing](CONTRIBUTING.md) — how to report an issue or propose a change.

### For developers and project collaborators

- [Project registry](docs/PROJECT_REGISTRY.md) — project goals, platform targets, constraints, and ownership.
- [Integration registry](docs/INTEGRATIONS.md) — connected services, verified status, and security boundaries.
- [Model experiment protocol](docs/MODEL_EXPERIMENTS.md) — how to record training and evaluation runs.
- [Model candidate shortlist](docs/MODEL_CANDIDATES.md) — provisional research leads; verify exact licenses and checkpoints before use.
- [Acer training recovery](docs/ACER_TRAINING_RECOVERY.md) — recover the reported Qwen3-0.6B run without inventing missing details.
- [Offline decision contract v2](docs/OFFLINE_DECISION_CONTRACT_V2.md) — experimental deterministic offline gate; separate from legacy previews and model evaluation.
- [Tool-routing safety evaluation](docs/TOOL_ROUTING_SAFETY_EVAL.md) — synthetic, evaluation-only refusal and ambiguity cases.
- [Production knowledge workflow](docs/PRODUCTION_KNOWLEDGE_WORKFLOW.md) — evidence, cross-department review, rights gates, and evaluation design.
- [Offline benchmark runner](docs/BENCHMARK_RUNNER.md) — how to evaluate saved model predictions.
- [Experiment tracker](experiments/README.md) — run metadata and benchmark result records.
- [Coding Agent workflow](docs/CODING_AGENT_WORKFLOW.md) — structured repository task handoffs.
- [Research synthesis](docs/RESEARCH_SYNTHESIS.md) — research findings and their sources.
- [Security policy](SECURITY.md) — how to report a security concern.
- [Database migrations](supabase/migrations/) — version-controlled database schema changes.

## Important limitations

- The STI calculation is a simplified, noise-free estimate.
- The gain-before-feedback calculation uses magnitude only and does not account for phase.
- Synthetic impulse responses are not measurements of real rooms.
- Equipment pinouts and OSC paths are not manufacturer-certified.
- The chat interface is currently a limited, deterministic command parser.
- Benchmark tooling evaluates recorded predictions; it does not itself load or run a model.

Read the relevant technical documentation before relying on any result. If a limitation is unclear, treat the output as experimental and ask for a qualified review.
