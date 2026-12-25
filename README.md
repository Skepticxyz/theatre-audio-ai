# Theatre Audio AI

A local-first interactive prototype for validated theatre-audio tooling. It combines a
browser interface, FastAPI backend, deterministic acoustic calculations, OSC encoding,
MIDI Show Control frame building, and session export.

## Safety model

The prototype does not control live audio, network transports, or MIDI hardware.
All generated protocol frames are previews. Acoustic estimates are explicitly labeled
and must not replace measured system analysis or manufacturer documentation.

## Run locally

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`.

## Run with Docker

```bash
docker compose up --build
```

Open `http://127.0.0.1:8000`.

## Interactive features

- Natural-language OSC requests, such as `Set channel 3 fader to 0.75`
- Natural-language MSC requests, such as `Fire cue 12.5 on MSC device 1`
- Guardrailed EQ feedback notches, such as `Add notch 1000 Hz -9 dB Q 8`
- Synthetic room analysis
- WAV impulse-response analysis
- Exact OSC and MSC hex previews
- JSON session export
- 5,000-row virtual theater actor dataset summary and sample preview

## API endpoints

| Endpoint | Purpose |
|---|---|
| `POST /api/session` | Create a session |
| `GET /api/session/{id}` | Read a session |
| `POST /api/chat` | Run a constrained operator request |
| `POST /api/acoustics/analyze` | Analyze a 16/32-bit WAV upload |
| `POST /api/synthetic/scenario` | Generate a synthetic room scenario |
| `POST /api/osc/encode` | Encode and validate an OSC frame |
| `POST /api/osc/decode` | Decode an OSC hex frame |
| `POST /api/msc/build` | Build a validated MSC frame |
| `POST /api/equalization/notch` | Clamp an EQ notch proposal |
| `GET /api/session/{id}/export` | Export session JSON |
| `GET /api/dataset/summary` | Summarize the 5,000-row virtual theater dataset |
| `GET /api/dataset/rows` | Return a paginated CSV row sample |

## Tests

```bash
.venv/bin/python tests/test_all.py
.venv/bin/python -m unittest tests/test_api.py
```

The API suite also validates all five WAV recordings supplied in
`tests/fixtures/wav/`. They are stereo 44.1 kHz fixtures used for upload and
analysis regression testing.

The training script remains optional and requires GPU-specific packages:

```bash
.venv/bin/python -m pip install -r requirements-training.txt
.venv/bin/python scripts/train_lora.py --base <open-weights-model-id-or-path>
```

## Project operations and model experiments

- [Project registry](docs/PROJECT_REGISTRY.md) — mission, platform targets, safety constraints, and canonical ownership.
- [Integration registry](docs/INTEGRATIONS.md) — connector responsibilities, verified status, and credential rules.
- [Model experiment protocol](docs/MODEL_EXPERIMENTS.md) — reproducible training and evaluation requirements.
- [Production knowledge workflow](docs/PRODUCTION_KNOWLEDGE_WORKFLOW.md) — evidence, cross-department review, rights gates, and evaluation design.
- [Research synthesis](docs/RESEARCH_SYNTHESIS.md) — cited model, dataset and task-specific research findings.
- [Offline benchmark runner](docs/BENCHMARK_RUNNER.md) — evaluate recorded predictions and produce JSON/CSV run results.
- [Experiment tracker](experiments/README.md) — run metadata template and benchmark-results index.
- [Coding Agent handoff](docs/CODING_AGENT_WORKFLOW.md) — repository-aware issue, branch, and PR workflow.
- [Supabase migrations](supabase/migrations/) — version-controlled database schema history.

Do not enter unverified benchmark values. The experiment index starts empty until a run
has valid metadata and measurements.

## Known limits

- STI is a simplified noise-free estimate.
- Gain-before-feedback is magnitude-only and ignores phase.
- Synthetic impulse responses are not measured room data.
- Seed pinouts and OSC paths are not manufacturer-certified.
- The chat assistant is a deterministic local command parser; an LLM orchestration
  adapter can be added later without exposing protocol or arithmetic to the model.
