# Project overview

## Theatre Audio AI in plain language

Theatre Audio AI is a public software experiment about making technical theatre audio work easier to understand and support.

The project explores how ordinary software, audio analysis, and eventually AI models could help theatre sound teams with tasks such as understanding audio problems, working with acoustic information, organizing technical knowledge, and preparing show-control data for a person to review.

It is being developed with input from practical theatre and live-audio workflows. The aim is not to replace sound engineers, automate artistic decisions, or run a show without people.

**License status:** The repository does not currently contain a `LICENSE` file. Until a license is selected and added, do not assume that public access grants permission to reuse, modify, or redistribute the code. Data, recordings, model weights, and research materials each need their own rights and license checks.

## The problem it is exploring

Theatre sound work brings together many kinds of knowledge: audio engineering, acoustics, equipment documentation, signal flow, show-control systems, production communication, and the creative goals of a particular show.

That knowledge can be difficult to search, explain, and apply consistently. Theatre Audio AI explores whether a focused set of tools and carefully evaluated AI assistance can make some of that work more accessible.

## What exists now

The repository contains a working software prototype with:

- A browser interface and a Python/FastAPI backend.
- Deterministic acoustic calculations and synthetic room scenarios.
- WAV-file analysis tools.
- Constrained EQ notch proposals for human review.
- OSC and MIDI Show Control message builders and decoders that produce previews only.
- Session storage and JSON export.
- A synthetic theatre dataset for software and workflow demonstrations.

The current synthetic dataset has no actor-identity column. It must not be used to claim actor-disjoint or performer-generalization performance unless identity metadata and properly grouped evaluation splits are added.
- Tests, optional model-training infrastructure, and offline benchmark tooling.

These are separate capabilities within an evolving prototype. Their presence does not mean every workflow is fully integrated into one AI assistant.

## What AI means in this project

The current chat feature is a limited command parser. It recognizes supported request patterns and routes them to application code. It is not yet a general-purpose, trained theatre-audio model.

The repository also includes optional training and evaluation tools. Those tools make it possible to run and measure experiments, but they are not proof that a model is trained, useful, or ready for production.

In the [Acer pilot](ACER_TRAINING_RECOVERY.md), a small model produced correctly structured responses for all 20 reviewed requests. It chose the wrong action eight times. The results support further offline research. The application still uses its existing parser.

## Desktop-first and local-first

The core application is intended for computers, including macOS Apple Silicon and x86-based desktop systems. The current product scope does not include iOS or Android applications.

The API is protected by a server-configured bearer token (`THEATRE_AUDIO_API_TOKEN`, at least 32 characters). The browser asks for this token when the interface starts. Session-specific read and chat operations also use a session token returned when a session is created.

Local-first means the basic application is designed to run on the user's own computer rather than requiring a paid cloud AI service for every request. Optional research or deployment integrations may exist, but they are not required to understand the prototype.

## Safety and human control

The prototype does not connect to live audio equipment and does not transmit OSC or MIDI Show Control messages. These outputs are built for inspection and testing only.

Calculations, validation, and protocol formatting remain under deterministic application control. Any future AI component must work within those limits. A person remains responsible for checking results and making operational decisions.

## Who might find it useful?

- **Theatre practitioners:** to explore tools that relate to sound design, audio engineering, and production work.
- **Software developers:** to study a domain-specific application with APIs, deterministic processing, tests, and model-evaluation infrastructure.
- **Students and educators:** to explore how software and AI research can connect to technical theatre.
- **Potential collaborators:** to identify a specific workflow, contribute an example, improve documentation, or help validate a feature.

## How to explore the repository

1. Start with the root [README](../README.md) to install and run the prototype.
2. Use the [glossary](GLOSSARY.md) if the terminology is unfamiliar.
3. Review the [project registry](PROJECT_REGISTRY.md) for scope and constraints.
4. Read the [model experiment protocol](MODEL_EXPERIMENTS.md) before interpreting training or benchmark claims.
5. Check the [contribution guide](../CONTRIBUTING.md) before proposing a change.

## What success looks like

A useful future version should provide reliable, explainable assistance for real theatre-audio tasks; work within clearly documented equipment and safety limits; respect data and media rights; and demonstrate its quality through reproducible tests and benchmarks.

Until those conditions are met, this project should be understood as an experimental prototype and research effort.
