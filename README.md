# Theatre Audio AI

**An open-source experiment exploring how AI and practical software tools can support theatre sound teams.**

Theatre Audio AI is a local-first project for people who work in theatre sound, live audio, and production. It brings together audio-analysis tools, acoustic calculations, show-control message previews, and research into AI models that could help with technical theatre work.

The goal is to make specialist audio work easier to understand and support — without letting an AI system take control of a live show.

> **Project status:** This is an experimental prototype, not a finished AI assistant. Several useful software tools already work, but a trained model has not yet been integrated and verified as a reliable theatre-audio assistant.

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
- **Developer interfaces:** use the FastAPI backend and its documented endpoints.

The chat interface currently uses a **deterministic command parser** for a limited set of requests. It is not yet a fully integrated large language model.

## What is still being developed?

- Integrating and evaluating an AI model for theatre-specific tasks.
- Building reliable, rights-cleared datasets for training and testing.
- Measuring model quality, speed, and hardware requirements using repeatable benchmarks.
- Improving workflows for sound engineers and production teams.
- Expanding documentation and examples based on verified capabilities.

The optional training script and benchmark tools are research infrastructure. Their presence does not mean a model has been successfully trained, integrated, or shown to perform well. See the [model experiment protocol](docs/MODEL_EXPERIMENTS.md) for how results must be recorded.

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

### Run with Python

From a terminal:

```bash
git clone https://github.com/Skepticxyz/theatre-audio-ai.git
cd theatre-audio-ai

python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

To stop the local server, return to the terminal and press `Ctrl+C`.

### Run with Docker

If Docker is installed:

```bash
docker compose up --build
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000).

## How the project is put together

At a high level:

1. A person uses the browser interface or calls an API endpoint.
2. The FastAPI application receives the request.
3. Deterministic application code performs calculations, checks inputs, or builds a message preview.
4. The application returns the result for a person to inspect and decide what to do next.

The design keeps calculations, protocol formatting, and safety checks in ordinary application code rather than asking an AI model to make those decisions. A future model may help interpret requests or explain results, but it must not bypass those safeguards.

## API reference

When the application is running, its interactive API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

| Endpoint | What it does |
|---|---|
| `POST /api/session` | Create a session |
| `GET /api/session/{id}` | Read a session |
| `POST /api/chat` | Process a supported command |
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

```bash
.venv/bin/python tests/test_all.py
.venv/bin/python -m unittest tests/test_api.py
```

The API test suite also checks the WAV fixtures in `tests/fixtures/wav/`.

## Project documentation

### Start here

- [Project overview](docs/OVERVIEW.md) — the purpose, current capabilities, and limitations in plain language.
- [Glossary](docs/GLOSSARY.md) — explanations of audio, software, and AI terms used in this repository.
- [Contributing](CONTRIBUTING.md) — how to report an issue or propose a change.

### For developers and project collaborators

- [Project registry](docs/PROJECT_REGISTRY.md) — project goals, platform targets, constraints, and ownership.
- [Integration registry](docs/INTEGRATIONS.md) — connected services, verified status, and security boundaries.
- [Model experiment protocol](docs/MODEL_EXPERIMENTS.md) — how to record training and evaluation runs.
- [Offline benchmark runner](docs/BENCHMARK_RUNNER.md) — how to evaluate saved model predictions.
- [Experiment tracker](experiments/README.md) — run metadata and benchmark result records.
- [Coding Agent workflow](docs/CODING_AGENT_WORKFLOW.md) — structured repository task handoffs.
- [Research synthesis](docs/RESEARCH_SYNTHESIS.md) — research findings and their sources.
- [Database migrations](supabase/migrations/) — version-controlled database schema changes.

## Important limitations

- The STI calculation is a simplified, noise-free estimate.
- The gain-before-feedback calculation uses magnitude only and does not account for phase.
- Synthetic impulse responses are not measurements of real rooms.
- Equipment pinouts and OSC paths are not manufacturer-certified.
- The chat interface is currently a limited, deterministic command parser.
- Benchmark tooling evaluates recorded predictions; it does not itself load or run a model.

Read the relevant technical documentation before relying on any result. If a limitation is unclear, treat the output as experimental and ask for a qualified review.
