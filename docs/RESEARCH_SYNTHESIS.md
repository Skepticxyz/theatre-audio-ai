# Theatre Audio AI — Research Synthesis

Last reconciled: 2026-12-25
Research workspace: [Undermind — Theatre Audio AI](https://app.undermind.ai/projects/5fae9845-a659-4554-acf7-6f00ee47f932)

## Executive finding

The literature supports a modular, task-specific audio stack rather than one general theatre-audio model. Current papers provide useful candidates and evaluation methods, but none establishes theatre-domain accuracy or real-time feasibility on the project's target desktop hardware. No model is selected or approved by this synthesis.

## Separate the audio tasks

1. **Clip-level sound tagging:** classify short clips/windows. Useful for broad event labels, but not precise cue timing.
2. **Temporal sound-event detection (SED):** produce frame-wise event activity and timestamps. Needed to detect when a sound begins or ends.
3. **Audio-text matching / open-vocabulary retrieval:** match a recording to a natural-language description or query. Useful for search and exploratory labeling, but not a substitute for calibrated event detection.
4. **Spatial localization / SELD:** estimate direction or source position. Requires suitable multichannel/microphone-array data and evaluation, not just a clip classifier.
5. **Speech and actor activity:** a narrower audiovisual track; keep separate from general stage-sound recognition.

## Research anchors and implications

- **MAEB (2026)** compares audio embedding models across many tasks and finds no single model dominates everything. Model choice must be task-specific. [[MAEB DOI](https://doi.org/10.48550/arXiv.2602.16008)] (Undermind key: Ass26)
- **COSED (2026)** is relevant to open-vocabulary, temporally localized sound-event detection. Its benchmark spans non-theatre domains and does not demonstrate low-resource live-theatre performance or target-device latency. [[COSED](https://arxiv.org/abs/2609.30083)] (Sch26)
- **OpenBEATs (2025)** is a promising general-purpose audio-encoder research direction with code/checkpoint releases described by the paper. Exact checkpoint license, training-data rights and distribution terms still require independent verification. [[OpenBEATs DOI](https://doi.org/10.1109/WASPAA66052.2025.11230965)] (Bha25)
- **Efficient sound-event detection (2025)** investigates low-complexity frame-wise models and sequence-model trade-offs. Useful for a compact temporal-SED shortlist, but not validated on theatre recordings or project hardware. [[Efficient SED DOI](https://doi.org/10.48550/arXiv.2503.11373)] (Mor25)
- **Parameter-efficient AST adaptation (2023/2024)** reports an adapter approach updating a small fraction of model parameters. This supports investigating adapter methods later, not assuming they will fit local hardware or work on our data. [[PETL AST DOI](https://doi.org/10.1109/MLSP58920.2024.10734776)] (Cap23)
- **Tragic Talkers (2022)** is the closest theatre-adjacent dataset in this search: Shakespeare performance excerpts with microphone arrays, camera views, voice-activity labels, pose/face data and dialogue transcription. It is narrow (speech/actors, not general stage sound), and reuse rights need checking. [[Tragic Talkers DOI](https://doi.org/10.1145/3565516.3565522)] (Ber22)
- **FSD50K (2020)** offers a large human-labelled general sound-event dataset and the paper describes Creative Commons licensing. This is not blanket approval for every clip or every use: verify each asset's license, attribution, source and commercial-use terms. [[FSD50K DOI](https://doi.org/10.48550/arXiv.2010.00475)] (Fon20)
- **AudioSet (2017)** provides a broad audio-event ontology and labels, but its YouTube-segment basis does not make source recordings automatically reusable. Treat it as an ontology/reference point unless exact asset access and rights are established. [[AudioSet DOI](https://doi.org/10.1109/ICASSP.2017.7952261)] (Gem17)

## Recommended work order

1. Continue desktop-independent application, documentation and deterministic-tool quality work.
2. Build an ontology and annotation specification for theatre events: props, scenery, stage machinery, footsteps, applause, room/PA artifacts, music, speech and confusable sounds. Define unknown/other labels and timing conventions.
3. Audit candidate data at the individual-asset level before importing waveforms. Preserve provenance, source URI, exact license, attribution, rights status and exclusions.
4. Design held-out evaluation grouped by show, venue, session, performer/actor where relevant, and recording device. Preserve unseen venues/sessions and unknown/confusable sounds.
5. Later, compare deterministic baselines and pretrained inference using identical windows, sample rates, thresholds and metrics. Record p50/p95/p99 latency, RAM/VRAM, throughput, false alarms/hour, misses, class-wise precision/recall/F1, open-set rejection and failures/timeouts.
6. Keep actor/speech audiovisual evaluation separate from non-speech stage sound and spatial localization.

## Decisions and non-claims

- This document does not select a winning model or certify any dataset/checkpoint license.
- No study in this search reports the required end-to-end measurements on the project's target machines.
- A published benchmark result outside theatre is not a Theatre Audio AI result.
- The [partially recovered Acer pilot](ACER_TRAINING_RECOVERY.md) measured text intent extraction. Its results cannot establish audio recognition performance.
