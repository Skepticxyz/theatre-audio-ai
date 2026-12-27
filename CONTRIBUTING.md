# Contributing

Thank you for your interest in Theatre Audio AI. Contributions can include code, documentation, tests, research references, bug reports, and carefully reviewed theatre-audio examples.

You do not need to be an expert in every part of the project. Please explain your assumptions and ask questions when a workflow or technical term is unclear.

## Before you start

1. Read the [project overview](docs/OVERVIEW.md).
2. Read the [changelog](CHANGELOG.md) for current evidence and open limitations, and check the [project registry](docs/PROJECT_REGISTRY.md) for the project's scope and non-negotiable constraints.
3. Search existing issues and pull requests to see whether the topic is already being discussed.
4. For larger changes, open an issue first to describe the problem and proposed approach.

## Development setup

The current prototype uses Python. The root README explains how to create a virtual environment, install the application dependencies, and run the local server.

Install the development dependencies and run the repository tests from the root directory.

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m unittest discover -s tests -v
```

On Windows PowerShell, use `.venv\Scripts\python.exe` in place of `.venv/bin/python`.

For v2 pipeline changes, also run the [isolated Python 3.12 CPU checks](docs/TRAINER_V2_INTEGRATION.md). The standard development environment can skip optional ML tests. Report skips separately. Use only the synthetic self-test fixtures in CI.

If a test cannot be run, say so and explain why. Do not report a test as passing unless it was actually run.

## Pull request expectations

A good pull request should:

- Explain the problem and the change in plain language.
- Keep the change focused and reviewable.
- Include tests for changed behavior where practical.
- Update documentation when behavior, setup, or limitations change.
- Report the exact tests and checks that were run.
- Identify any impact on safety, privacy, data rights, integrations, or deployment.
- Separate verified behavior from assumptions and future plans.

Use a feature branch and open a pull request. Keep the change focused and make the review history easy to follow.

## License and reuse

The repository currently has no `LICENSE` file. Do not assume that public visibility grants permission to reuse, modify, or redistribute project code. Before contributing third-party code, audio, datasets, model weights, or documentation, verify the exact license and any attribution, performer, recording, or commercial-use restrictions. A project license must be selected by the repository owner; contributors should not add one on their own.

## Safety and data rules

- Do not add code that sends live OSC or MIDI Show Control messages, fires cues, or controls audio equipment.
- Keep show-control output as a preview unless the project's safety requirements are formally changed and reviewed.
- Do not commit secrets, credentials, private recordings, or personal production information.
- Do not add audio, scripts, datasets, model weights, or documentation copied from third parties unless their license and applicable rights have been checked.
- Label synthetic examples clearly. Never present generated examples as real production data or measured results.
- Do not claim that an AI model has been trained, integrated, or benchmarked unless the evidence is recorded and reproducible.

## Documentation contributions

Prefer clear explanations and concrete examples. Introduce an acronym in full the first time it appears, link to a glossary entry when useful, and explain what a feature does as well as what it does not do.

## Questions and suggestions

If you are unsure where a contribution belongs, open an issue describing the use case, the intended audience, and what outcome would be helpful.
