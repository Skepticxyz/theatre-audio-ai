# Temporal Feedback Screening (Research-Derived)

This feature independently implements the NINOS2-T normalized inverse-sparsity equation reported by Mounir, Bernardi and van Waterschoot (2025). It does not copy the authors' code or dataset.

Paper: https://doi.org/10.1186/s13636-025-00399-1

For each frequency bin, use Q consecutive linear-magnitude STFT values x and calculate:

    score = (||x||2 / ||x||4 - 1) / (Q^(1/4) - 1)

The score is intended to range from 0 to 1. A score near 1 means magnitude is relatively consistent across the temporal window; a score near 0 means energy is concentrated in one or very few frames. The paper reports 1024-sample STFT frames and Q=32 for speech / Q=96 for music at 50 frames/s in its 16 kHz evaluation. This implementation defaults to a 64 ms frame and 20 ms hop, scaling sample counts to the input rate, and requires the caller to choose Q.

## Numerical convention

The paper does not define the all-zero-window case. This implementation assigns zero to an all-zero window. This is an explicit implementation convention, not a value prescribed by the paper.

The paper's equations express the feature using STFT magnitudes, while its experimental section says most features were calculated on log-magnitude from a single spectrum sideband. This implementation uses linear STFT magnitude to follow the stated equation and documents that choice; it is not an exact reproduction of the paper's experimental preprocessing.

## Important limitations

- The score is not a probability or confidence that feedback exists.
- Persistent musical tones and sustained effects can also score highly.
- The paper's early music PR-AUC is 0.21, so this feature must not be used alone to control EQ.
- The implementation ranks bins but applies no threshold, confirms no feedback, generates no EQ proposals and sends no control data.
- The article is CC BY-NC-ND 4.0; this implementation is independently written from the published equation. The paper does not specify a separate license for its linked code/data; neither is copied or redistributed here.

## Run

    python scripts/screen_feedback_wav.py path/to/recording.wav --window-frames 32 --top-k 3

Supports 16-bit and 32-bit PCM WAV. Each channel is analyzed independently. Defaults correspond to 64 ms frames and 20 ms hops; use Q=96 to inspect the longer music window from the paper. Output is JSON with top-ranked frequency-bin candidates per window. Scores are not probabilities.

## Next work

Combine temporal persistence with independent evidence: spectral growth/decay, tonal/harmonic context, source type, channel routing, and (when measured) transfer-function/phase/coherence information. Evaluate false alarms per hour, missed events and detection latency on representative theatre material before calibrating thresholds or proposing EQ.
