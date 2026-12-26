# Live-Sound Diagnostics Research

Last updated: 2026-12-25. Status: first evidence synthesis completed; ongoing literature review is available in the Undermind workspace.

## Product framing

Theatre Audio AI's primary product is a technical audio-engineering assistant. Script, cue sheet, QLab file, creative conversations and equipment inventory provide production context; they are not the primary intelligence task.

Core technical workflows:
1. diagnose acoustic feedback and EQ issues;
2. diagnose gain structure and signal-flow/routing faults;
3. model actual console, DSP, microphone, wireless, amplifier and loudspeaker capabilities;
4. recommend precise corrective actions with evidence, uncertainty and expected side effects;
5. require engineer approval before any live change.

Keep near-term work remote/phone-friendly, CPU-capable, local-first and zero-cost-first. The [Acer pilot](ACER_TRAINING_RECOVERY.md) evaluated text commands. It provides no measurements of live audio diagnostics.

## Feedback is a closed-loop stability problem

Acoustic feedback is produced by a microphone-to-loudspeaker-to-room-to-microphone loop. Stability depends on loop gain and phase, room and transducer responses, directivity and placement—not on a frequency peak alone. Maximum stable gain (MSG) is distinct from audible coloration or ringing below the instability threshold. [Wat11](https://doi.org/10.1109/JPROC.2010.2090998)

A narrow spectral peak may be a musical note, sustained effect, resonant source or feedback. Green's magnitude-slope-deviation study reports good results for tested speech and classical music but poor detection in a rock-music scenario, even with a longer spectral history. Its proposed notch-depth method also has a cancellation-time trade-off. [Gre16](https://www.semanticscholar.org/paper/04c673bf70d6a136acfe772e950a82185a75b8ad)

Adaptive feedback cancellation is a closed-loop estimation problem. Near-end and loudspeaker signals are correlated; decorrelation choices affect maximum stable gain and sound quality, with a reported trade-off between those measures. [Wat09](https://www.semanticscholar.org/paper/f43ee68e5d7fd5bb67da76bf16f5ca9c6046d5e5)

PEM-AFROW models a room impulse response under closed-loop microphone-amplifier-loudspeaker conditions and studies adaptation control and efficient subband/frequency-domain implementations. [Rom07](https://www.semanticscholar.org/paper/1689ba58a94a70cfe17d49a1bb1bcbd349e80cf0)

### NINOS2-T temporal persistence research

A 2025 study proposes NINOS2-T, a normalized inverse-sparsity feature computed over the temporal magnitude history of every STFT frequency bin, rather than selecting only prominent peaks first. For a frequency bin with Q consecutive magnitudes x, its feature is:

    score = (||x||2 / ||x||4 - 1) / (Q^(1/4) - 1)

The intended range is 0–1: a single-frame transient tends toward 0; a component with similar magnitude across the whole window tends toward 1. The study selected a 1024-sample STFT frame, Q=32 for speech and Q=96 for music, at 50 frames/s, retaining the top feature bin per frame. [Mou25](https://doi.org/10.1186/s13636-025-00399-1)

Reported precision-recall AUC:

| Material | Full evaluation | Early evaluation |
|---|---:|---:|
| Speech | 0.82 | 0.63 |
| Music | 0.53 | 0.21 |

This is evidence that persistence can help surface low-level candidates, but not that it reliably distinguishes feedback from musical tones. Music performance remains weak, especially for early detection. The paper's dataset is simulated and its article license is CC BY-NC-ND 4.0; the paper does not specify a separate license for the linked dataset or code. Do not copy the source code or reuse the dataset until the respective license and third-party recording terms are verified.

An independent implementation must document its own numerical convention for an all-zero temporal window; the paper does not specify epsilon/zero handling. Use the equation as a candidate score only, not a feedback verdict.

### Temporal detector research

A 2022 two-stage temporal detector first flags permissive candidates using magnitude-gradient mean, gradient standard deviation, absolute mean gradient change and magnitude-slope deviation; a longer-history stage rejects some speech-related false alarms. The article reports an 82 ms nominal minimum delay, a 1.222 s initial history-fill period, and above-80% recall for simulated underdamped howls below MSG after false-alarm rejection. It also reports residual false alarms, and its thresholds were tuned in a relatively clean simulated car-cabin channel. [Alk22](https://doi.org/10.3390/acoustics4040060)

This is a research design, not a validated production detector. Its article does not expose every decision-tree threshold; reproducing it requires reviewing the linked MATLAB code and its licensing/dependencies. Its speech-reinforcement focus does not establish performance for theatre music and effects.

### Requirements derived from the feedback literature

A feedback diagnostic should combine, when available:
- spectral persistence and frequency stability;
- growth/decay rate;
- tonal/harmonic discrimination;
- source/programme context (speech, music, effects);
- channel and routing context;
- actual loop/transfer-function evidence, including phase/coherence where measurement permits.

It should return evidence and uncertainty, not a binary "feedback" label based only on an offline recording. Evaluate false alarms per hour, misses, time-to-detection, time-to-stabilization, maximum stable gain improvement, spectral deviation, speech/music quality change and latency. Test dense music, sustained tones, effects, speech and non-feedback resonances.

## Measurement and EQ

A separate measurement subsystem should distinguish measured facts from inferences. Swept-sine methods support transfer-function and impulse-response measurement and can separate harmonic distortion under suitable conditions. [Mul01](https://www.semanticscholar.org/paper/a3ff5ce078ada876f3cedd604d2045bf68a6ba99) [Far00](https://www.semanticscholar.org/paper/aeaba8bb33cad2f6914cc02c76c52064d58a8136)

Record reference availability, clock alignment, signal-to-noise conditions, coherence, calibration, measurement position and whether the system was stationary. Transfer functions provide magnitude and phase; coherence helps assess measurement reliability. Impulse responses expose arrival times and reflections. These measurements require an appropriate reference signal and calibrated setup.

Room-response EQ is position-dependent. A single-point correction may worsen response elsewhere; multi-point methods trade exact correction at one point for a broader useful region. Deep notches, non-minimum-phase behavior and measurement error make exact inversion risky. Regularization, bounded filters and conservative gains are important. [Cec17](https://doi.org/10.3390/app8010016)

Parametric EQ controls gain, center frequency and Q/bandwidth. Minimum-phase IIR filters are attractive for low latency; FIR or linear-phase designs can introduce greater latency. Do not boost below a loudspeaker's effective operating range or attempt to fill deep spatial nulls with large boosts. [Val16](https://doi.org/10.3390/app6050129)

Recommendations should state the target listening/control region, measurement quality, spatial assumptions, expected audible effect and risk. A measured dip is not automatically a fault to boost.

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

## Equipment capability and signal-flow requirements

An equipment profile should include:
- exact manufacturer, model, hardware revision, firmware/software version;
- manual/document revision, source URL, page/section and retrieval date;
- verification status and explicit unknowns;
- ports: direction, connector, transport/protocol, channel count, sample rates, bit depths, clocking and format;
- processing: EQ band count, filter types, frequency/Q/gain limits, HPF/LPF, dynamics, delay, polarity, bus/matrix counts;
- optional feature/licence dependencies;
- control interfaces: documented protocol, read/write support, supported firmware, docs and authentication requirements;
- all write-capable interfaces remain subject to operator approval.

Represent the system as a directed graph of equipment nodes, ports and connections. Validate device/port existence, output-to-input direction, channel capacity, transport and documented sample-rate compatibility. Model converters as explicit devices. Treat routing cycles as warnings for engineer review, not automatic errors, because some intentional routing topologies can be cyclic. Never transmit configuration or control commands from graph validation.

The existing Supabase public.equipment table already has manufacturer, model, category, specifications JSON, source_urls, verification_status and notes. It is empty. The equipment profile implementation maps to that table but does not write to the live database or change its schema.

## Human authorization and operational safety

Human-centric AI mixing research presents recommendations to expert engineers rather than hiding decisions in automatic control; its evaluation involved only three professionals, so it is a design precedent, not broad proof of benefit. [Tsi20](https://doi.org/10.5281/zenodo.4813436)

Use a read-only default. Every diagnosis should include evidence, alternatives, uncertainty, scope and timestamps. Preview exact target, parameter, current/proposed value, expected effect, risk and rollback. Require fresh approval for each specific live action, recheck device identity/current state before execution, read back state where possible, and preserve an audit/rollback record. A stale or mismatched state should abort the action.

## Open-source design reference (not approved for reuse)

https://github.com/audiojs/defeedback describes a feedback-suppression architecture with separate spectral analysis, persistence/stability/growth tracking and a pooled IIR notch bank. Its README claims zero-sample direct-path latency and simulation tests involving growing howling over music. These are repository-authored claims, not independently reproduced by Theatre Audio AI. License, implementation quality, platform compatibility and behavior must be checked before any reuse. Do not treat it as a verified dependency.

## Current implementation status

- PR #8 adds offline programme-audio analysis for 16-bit/32-bit PCM WAV, with level, clipping, DC offset and narrowband candidate reporting. It does not confirm feedback or apply EQ.
- PR #9 adds equipment capability profiles, evidence requirements and non-destructive signal-flow validation. GitHub Actions tests passed for the current PR head.
- No live console, DSP, microphone, measurement microphone, network audio or control protocol has been connected.
- No live Supabase schema/data change, Vercel deployment or paid compute has been performed.

## Key sources

- van Waterschoot & Moonen (2011), *Fifty Years of Acoustic Feedback Control: State of the Art and Future Challenges*. https://doi.org/10.1109/JPROC.2010.2090998
- van Waterschoot & Moonen (2010), *Comparative evaluation of howling detection criteria in notch-filter-based howling suppression*. https://www.semanticscholar.org/paper/5340f1a28ff0d9c0bbed219824fac60ef16058f9
- Green (2016), *Assessing the Suitability of the Magnitude Slope Deviation Detection Criterion for Use in Automatic Acoustic Feedback Control*. https://www.semanticscholar.org/paper/04c673bf70d6a136acfe772e950a82185a75b8ad
- Mounir, Bernardi & van Waterschoot (2025), *Robust and early howling detection based on a sparsity measure*. https://doi.org/10.1186/s13636-025-00399-1
- Alkaher & Cohen (2022), *Temporal Howling Detector for Speech Reinforcement Systems*. https://doi.org/10.3390/acoustics4040060
- van Waterschoot & Moonen (2009), *Assessing the acoustic feedback control performance of adaptive feedback cancellation in sound reinforcement systems*. https://www.semanticscholar.org/paper/f43ee68e5d7fd5bb67da76bf16f5ca9c6046d5e5
- Müller & Massarani (2001), *Transfer-Function Measurement with Sweeps*. https://www.semanticscholar.org/paper/a3ff5ce078ada876f3cedd604d2045bf68a6ba99
- Cecchi, Carini & Spors (2018), *Room Response Equalization—A Review*. https://doi.org/10.3390/app8010016
- Välimäki & Reiss (2016), *All About Audio Equalization: Solutions and Frontiers*. https://doi.org/10.3390/app6050129
- Tsiros & Palladini (2020), *Towards a Human-Centric Design Framework for AI Assisted Music Production*. https://doi.org/10.5281/zenodo.4813436
- Kuramata, Okano & Obata (2023), *Possible Solutions for the Vendor Lock-in Control Protocol in IP-based Production Systems*. https://doi.org/10.5594/m001983
- Zhang et al. (2023), *Hybrid AHS: A Hybrid of Kalman Filter and Deep Learning for Acoustic Howling Suppression*. https://arxiv.org/abs/2305.02583
