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

### Hardware requirements and recommended configurations

These are **planning targets, not certified minimum specifications**. The current deterministic toolkit does not need a dedicated GPU or a downloaded LLM. The AI model and optimizer are still experimental; verify performance on the exact machine and runtime before relying on these estimates.

| Workload | Entry-level planning target | Recommended for sustained work |
|---|---|---|
| Local toolkit, API, and small WAV analysis | 64-bit CPU, 2–4 cores, 8 GB RAM/unified memory, 10 GB free SSD; CPU only | 4–8 cores, 16 GB memory, 20 GB free SSD; more for large audio inputs and Docker |
| Development, automated tests, local reference library | 4-core CPU, 8 GB memory, 20 GB free SSD | 6–8 cores, 16 GB memory, 50 GB free SSD |
| Experimental Qwen3-0.6B quantized inference | 8 GB system/unified memory, CPU or supported accelerator | 16 GB memory; 4–6 GB discrete VRAM if GPU-equipped |
| Experimental 1.7B–4B quantized model comparison | 16 GB system/unified memory; CPU or supported GPU with 6–8 GB VRAM | 24–32 GB system/unified memory or 12 GB discrete VRAM; measure context and peak memory |
| Small Qwen3-0.6B LoRA experiments | 8 GB CPU RAM for tiny reference runs; 16 GB system/unified memory or 6 GB supported VRAM for practical trials | 32 GB system RAM + 12–16 GB GPU VRAM, or 24–32 GB Apple unified memory; 50 GB free SSD |
| Future larger-model or 50k–100k-example training | No certified minimum; validate a smaller run first | 32–64 GB system RAM, 16–24 GB supported VRAM or 32 GB+ Apple unified memory, 100 GB+ free SSD |

System RAM and discrete GPU VRAM are separate pools; on Apple Silicon the CPU and GPU share unified memory with the OS. Free SSD figures are working-space suggestions, not measured installation sizes. Dataset count mainly drives elapsed time and storage; batch size, total sequence length, model size, precision and activations drive peak memory. Two independent machines do not automatically pool RAM/VRAM for training.

#### Platform compatibility and examples

| Platform | CPU / GPU configuration | Practical fit |
|---|---|---|
| **Apple Silicon (ARM64)** | M1/M2/M3/M4 or newer; 8 GB base, 16 GB preferred for development; 24–32 GB+ for sustained experimental fine-tuning | Native macOS Python. CPU toolkit; MLX/MLX-LM or PyTorch Metal (MPS) for research. An M2 Air is portable and fanless; an M2 mini is better suited to sustained work. Verify adapter and tokenizer compatibility before using MLX. |
| **Intel x86-64** | Intel Core i5/i7 or Core Ultra class, 4–8+ cores, 16–32 GB RAM | Windows/Linux CPU toolkit; older Intel Macs only where supported macOS and Python dependencies remain available. Intel integrated graphics are not assumed to accelerate training. A supported Intel Arc GPU can use PyTorch XPU after runtime validation. |
| **AMD x86-64** | Ryzen 5/7 or comparable processor, 6–8+ cores, 16–32 GB RAM | Windows/Linux CPU toolkit. Can pair with NVIDIA CUDA GPUs or supported Radeon/ROCm GPUs. CPU vendor does not determine the GPU backend. |
| **NVIDIA discrete GPUs** | Existing GTX 1660 6 GB for small trials; RTX 3060 **12 GB** or RTX 5060 Ti **16 GB** variants for headroom; 24 GB for larger experiments | CUDA is the preferred first discrete-GPU research path on Windows/Linux. Verify driver, exact PyTorch wheel and quantization support. GTX 1660 lacks Tensor Cores; do not assume native BF16. |
| **AMD Radeon GPUs** | Supported 12–16 GB+ discrete GPU or supported Ryzen APU | ROCm/PyTorch compatibility depends on exact GPU, OS, ROCm and framework version. Windows support is not equivalent to the complete Linux stack; treat it as experimental until tested. |
| **Intel Arc GPUs** | Supported discrete Arc with 8–16 GB VRAM | PyTorch XPU is a research alternative, not a validated project backend; check exact device, OS, drivers, framework and quantizer. |

**Measured reference:** An independent Qwen3-0.6B CPU LoRA experiment used Linux x86-64 with two CPU cores, 8 GiB RAM and no GPU (96 example exposures in 117.62 seconds, 128-token maximum). This is not a throughput guarantee for theatre data or a verified minimum for this app. The v2 project training path still requires approved data, optimizer validation, and independent evaluation.

Start with hardware already available. For any prospective training machine, measure peak RAM/VRAM, tokens per second, thermals and storage using representative approved synthetic examples before scaling. Record the exact CPU/GPU, operating system, drivers, runtime versions, model revision and precision. See the [hardware and scale plan](docs/TRAINING_HARDWARE_AND_SCALE.md) for the full experiment design.

Platform references (vendor documentation): [Apple M2 mini](https://support.apple.com/en-us/111837), [M2 Air](https://support.apple.com/en-us/111867), [MLX LoRA](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md), [PyTorch CPU/CUDA](https://pytorch.org/get-started/locally/), [Metal MPS](https://docs.pytorch.org/docs/stable/notes/mps.html), [Intel XPU](https://docs.pytorch.org/docs/stable/notes/get_start_xpu.html), [AMD ROCm compatibility](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/), [NVIDIA RTX 3060](https://www.nvidia.com/en-us/geforce/graphics-cards/30-series/rtx-3060-3060ti/), [RTX 5060 Ti](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/), and [bitsandbytes compatibility](https://huggingface.co/docs/bitsandbytes/installation).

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

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) and paste the generated token when prompted.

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

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) and paste the token when prompted.

## How the project is put together

At a high level:

1. A person uses the browser interface or calls an API endpoint.
2. The FastAPI application receives the request.
3. Deterministic application code performs calculations, checks inputs, or builds a message preview.
4. The application returns the result for a person to inspect and decide what to do next.

The design keeps calculations, protocol formatting, and safety checks in ordinary application code rather than asking an AI model to make those decisions. A future model may help interpret requests or explain results, but it must not bypass those safeguards.

## API reference

When the application is running, its interactive API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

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

Install the development dependencies. The commands below cover common regression suites, including the offline guard. See the [CI workflow](.github/workflows/tests.yml) for the full test and audit sequence:

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m unittest tests.test_benchmark
.venv/bin/python -m unittest tests.test_decision_v2 tests.test_live_actuation_hints
.venv/bin/python tests/test_all.py
.venv/bin/python -m unittest tests/test_api.py
```

The API test suite also checks the WAV fixtures in `tests/fixtures/wav/`. GitHub Actions additionally runs dependency and secret scans; the checks on a pull request are the authoritative result for that commit. On Windows PowerShell, replace `.venv/bin/python` in the commands above with `.venv\Scripts\python.exe`.

## Project documentation

### Start here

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
