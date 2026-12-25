# Live-Sound Diagnostics Research

Last updated: 2026-12-25. Status: initial evidence synthesis; broader Undermind review is still running.

## Product framing

Theatre Audio AI's primary product is a technical audio-engineering assistant. Script, cue sheet, QLab file, creative conversations and equipment inventory provide production context; they are not the primary intelligence task.

Core technical workflows:
1. diagnose acoustic feedback and EQ issues;
2. diagnose gain structure and signal-flow/routing faults;
3. model actual console, DSP, microphone, wireless, amplifier and loudspeaker capabilities;
4. recommend precise corrective actions with evidence, uncertainty and expected side effects;
5. require engineer approval before any live change.

The current Acer computer is unavailable. Keep near-term work remote/phone-friendly, CPU-capable, local-first and zero-cost-first. Preserve the prior training run; do not invent or overwrite its artifacts.

## Feedback detection: important distinction

A narrow spectral peak alone is not proof of acoustic feedback. It can be a musical note, sustained effect, resonant source or feedback. A live-sound study of magnitude-slope-deviation detection reports good results among speech and classical music but poor detection in a rock-music scenario, even with a longer spectral history. The work also examines the trade-off between notch depth and time-to-cancel. [Gre16](https://www.semanticscholar.org/paper/04c673bf70d6a136acfe772e950a82185a75b8ad)

Adaptive feedback cancellation is a closed-loop estimation problem. Near-end and loudspeaker signals are correlated; decorrelation choices affect maximum stable gain and sound quality, and the paper reports a trade-off between those measures. [Wat09](https://www.semanticscholar.org/paper/f43ee68e5d7fd5bb67da76bf16f5ca9c6046d5e5)

PEM-AFROW models a room impulse response under closed-loop microphone-amplifier-loudspeaker conditions and studies adaptation control and efficient subband/frequency-domain implementations. [Rom07](https://www.semanticscholar.org/paper/1689ba58a94a70cfe17d49a1bb1bcbd349e80cf0)

A separate evaluation compares detection criteria, Constant-Q analysis and use of an additional microphone to improve feedback assessment and maximum-stable-gain estimation. [Pro12](https://www.semanticscholar.org/paper/91b44efdfbfb796669c51f0bfa1eb170908d8977)

Hybrid AHS combines frequency-domain Kalman filtering with a recurrent neural network. Its authors explicitly evaluate streaming behavior in a recursive acoustic loop and report real-recorded tests using a small 0.13M-parameter LSTM. The paper also describes a suppression-versus-distortion trade-off. It is a research candidate, not a production-ready feature for our application. https://arxiv.org/abs/2305.02583

### Requirements derived from this evidence

A feedback diagnostic should combine, when available:
- peak prominence and frequency stability;
- growth rate and persistence across successive frames;
- tonal/harmonic discrimination;
- the source/programme context (speech, music, effects);
- channel and routing context;
- actual loop/transfer-function evidence, including phase/coherence where measurement permits.

It should return evidence and uncertainty, not a binary "feedback" label based only on an offline recording. Evaluation should include false alarms per hour, misses, time-to-detection, time-to-stabilization, maximum stable gain improvement, spectral deviation, speech/music quality change and latency. Test dense music, sustained tones, effects, speech and non-feedback resonances.

## Manufacturer documentation examples

These examples demonstrate why the equipment model must be exact and versioned. They do not imply that the user owns or uses these devices.

### Allen & Heath SQ

Official SQ Reference Guide, firmware V1.5.0:
https://www.allen-heath.com/content/uploads/2023/05/SQ_ReferenceGuide_V1_5_0.pdf

The guide describes 96 kHz variable bit-depth processing. It documents 48 input channels, 12 stereo mix channels, 4 FX sends, 8 stereo FX returns, 3 stereo matrix buses, 8 DCAs and MIDI control over USB and TCP/IP. Its contents separately cover I/O patching, PEQ, GEQ, routing, metering/RTA, network setup, MIDI/DAW control and model-specific I/O. Firmware compatibility is version-sensitive.

### Yamaha CL series

Official CL5/CL3/CL Reference Manual:
https://data.yamaha.com/files/download/other_assets/8/329238/cl5_en_rm_c0.pdf

The manual covers input/output patching, direct outputs, mix/matrix bus routing, channel delay, EQ and dynamics. Indexed manual content describes EQ on input and output channels, including 4-band input EQ and 8-band output EQ. Do not generalize these values to other Yamaha product families or firmware revisions.

### Q-SYS Core 110f

Official product page:
https://www.qsys.com/products-solutions/q-sys/processing/core-110f/

The current page describes Core 110f v2 with 128 x 128 total network I/O channels, 48 kHz sampling, 24-bit A/D and D/A, analog input sensitivity range, USB channel support, and optional software-based Dante channel configurations. It explicitly notes the v2 no longer features 16 x 16 GPIO. Hardware revision and optional licensed features therefore belong in the capability model, not as assumptions attached to a family name.

## Open-source design reference (not approved for reuse)

https://github.com/audiojs/defeedback describes a feedback-suppression architecture with separate spectral analysis, persistence/stability/growth tracking and a pooled IIR notch bank. Its README claims zero-sample direct-path latency and simulation tests involving growing howling over music. These are repository-authored claims, not independently reproduced by Theatre Audio AI. License, implementation quality, platform compatibility and behavior must be checked before any reuse. Do not treat it as a verified dependency.

## Equipment capability requirements

An equipment profile should include:
- exact manufacturer, model, hardware revision, firmware/software version;
- manual/document revision, source URL, page/section and retrieval date;
- verification status and explicit unknowns;
- ports: direction, connector, transport/protocol, channel count, sample rates, bit depths, clocking and format;
- processing: EQ band count, filter types, frequency/Q/gain limits, HPF/LPF, dynamics, delay, polarity, bus/matrix counts;
- optional feature/licence dependencies;
- control interfaces: documented protocol, read/write support, supported firmware, docs and auth requirements;
- all write-capable interfaces remain subject to operator approval.

The existing Supabase public.equipment table already has manufacturer, model, category, specifications JSON, source_urls, verification_status and notes. It is empty. This PR models profiles in deterministic code and documents the mapping; it does not write to the live database or change its schema.

## Signal-flow validation requirements

Represent the system as a directed graph of equipment nodes, ports and connections. Validate:
- device and port existence;
- output-to-input direction;
- channel capacity;
- transport compatibility;
- documented sample-rate compatibility;
- optional bit-depth, clock-domain and protocol compatibility when data is known.

Model converters as explicit devices. Treat routing cycles as warnings for engineer review, not automatic errors, because some intentional routing topologies can be cyclic. Never transmit configuration or control commands from graph validation.

## Source record

- Green, M. C. (2016), *Assessing the Suitability of the Magnitude Slope Deviation Detection Criterion for Use in Automatic Acoustic Feedback Control*. https://www.semanticscholar.org/paper/04c673bf70d6a136acfe772e950a82185a75b8ad
- van Waterschoot, T. & Moonen, M. (2009), *Assessing the acoustic feedback control performance of adaptive feedback cancellation in sound reinforcement systems*. https://www.semanticscholar.org/paper/f43ee68e5d7fd5bb67da76bf16f5ca9c6046d5e5
- Rombouts, G., van Waterschoot, T. & Moonen, M. (2007), *Robust and Efficient Implementation of the PEM-AFROW Algorithm for Acoustic Feedback Cancellation*. https://www.semanticscholar.org/paper/1689ba58a94a70cfe17d49a1bb1bcbd349e80cf0
- Braun, S. & Pomberger, H. (2012), *Evaluation of various Algorithms to detect acoustic Feedback*. https://www.semanticscholar.org/paper/91b44efdfbfb796669c51f0bfa1eb170908d8977
- Zhang, H. et al. (2023), *Hybrid AHS: A Hybrid of Kalman Filter and Deep Learning for Acoustic Howling Suppression*. https://arxiv.org/abs/2305.02583
