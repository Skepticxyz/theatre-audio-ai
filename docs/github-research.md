# Public GitHub Research Sweep

Reviewed on 2026-12-22. These references informed architecture and evaluation
choices; no upstream code was copied wholesale.

## Selected references

- [attwad/python-osc](https://github.com/attwad/python-osc) — Unlicense.
  Provides OSC framing, bundles, UDP/TCP clients, dispatchers, and message
  builders. Inference: keep a typed protocol boundary and reject any
  model-generated payload before transport.
- [aiXander/Realtime_PyAudio_FFT](https://github.com/aiXander/Realtime_PyAudio_FFT)
  — MIT. Provides low-allocation FFT workers, smoothed L/M/H bands, noise
  gating, packet templates, silence states, and OSC/WebSocket publishing.
  Inference: keep DSP in deterministic workers and use preallocated OSC frames
  for any future live transport.
- [jmrplens/phonometry](https://github.com/jmrplens/phonometry) — MIT.
  Standards-oriented acoustic measurement, filter, room, and metrology library.
  Inference: retain explicit uncertainty and standards metadata instead of
  presenting approximate impulse-response calculations as normative results.
- [Ab-Romia/RAVDESS-emotion-recognition](https://github.com/Ab-Romia/RAVDESS-emotion-recognition)
  — MIT. Demonstrates actor-disjoint folds, class-weighted training, macro-F1,
  confusion matrices, calibration, and validation-tuned late fusion.
  Inference: an audio-visual system should never use random clip splits or allow
  actor identity to cross train/test boundaries.
- [google-ai-edge/mediapipe](https://github.com/google-ai-edge/mediapipe)
  — Apache-2.0. A cross-platform solution for face/hand/pose landmark extraction.
  Inference: MediaPipe is suitable for a future frame-to-landmark ingestion stage,
  with landmark schemas and privacy controls between capture and modeling.

## Findings applied to this prototype

1. Added reusable actor-disjoint fold construction and leakage assertions.
2. Added temperature-calibrated probability fusion with validation-tuned weights.
3. Added fallback behavior that keeps audio-only results if visual fusion is weaker.
4. Added dataset modeling warnings because the uploaded 5,000-row CSV has no actor
   identity column. It must be joined to an actor ID or equivalent outside identifier
   before any train/test split is considered valid.
5. Kept live hardware output disabled. Future OSC transport should use typed,
   allowlisted addresses and a separate explicit approval step.

## Acoustic references not yet adopted

Phonometry's declared Python floor is newer than this prototype environment. It
is not copied or installed automatically. A migration should isolate it behind
an audio-measurement adapter and retain cross-validation against the current
simple RT60/STI implementation.

## Safety and licensing conclusion

The selected primary references are permissively licensed or public-domain.
The repository has no copied upstream implementations in this sweep. The
Go-MSC repository found during discovery has unclear licensing and was not used.
