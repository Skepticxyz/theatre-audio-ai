# Offline Programme-Audio Diagnostics

## Purpose

The first diagnostic slice analyzes an existing PCM WAV recording without
connecting to a console, transmitting control data, or changing audio. It
reports per-channel peak/RMS level, crest factor, clipping, DC offset, and
narrowband spectral candidates that recur across analysis frames.

Run it with:

    python -m pip install -r requirements.txt
    python scripts/diagnose_wav.py path/to/recording.wav

The initial reader supports 16-bit and 32-bit PCM WAV. The analysis module
accepts normalized mono arrays or arrays shaped as (frames, channels).

## Programme audio vs impulse responses

Ordinary programme audio and measured room impulse responses are different
measurement objects. Do not feed arbitrary music, speech, or show playback
recordings into RT60, STI, or gain-before-feedback calculations. Keep the
existing room-acoustics workflow explicitly scoped to known impulse-response
measurements; use this new analyzer for programme recordings.

## Feedback and EQ limits

A narrowband spectral peak is only a candidate. It may come from a musical
note, sustained effect, resonant source, room mode, or feedback. A recording
alone cannot establish the live microphone/loudspeaker loop, loop phase, or
gain-before-feedback. The analyzer therefore reports persistence and
prominence but does not label feedback as confirmed or create an EQ cut.

The next engineering step is to combine this screening with appropriate live
measurement/loopback evidence and an equipment profile. Only deterministic
validation may bound a proposed EQ change, and an operator must approve it.

## Follow-on work

1. Add a separate FastAPI endpoint for programme-audio uploads.
2. Define an equipment capability profile: console/DSP model and firmware,
   input/output topology, EQ bands and filter types, frequency/Q/gain limits,
   sample rates, available dynamics, and documented control interfaces.
3. Build signal-flow graph validation for sources, stage boxes, console buses,
   DSP, amplifiers, and loudspeakers.
4. Add measurement-aware feedback evaluation with labelled synthetic and
   rights-cleared recorded examples; report false alarms/hour and misses.
5. Add an operator review loop that records accepted, edited, and rejected
   recommendations with provenance.

All recommendations remain previews. No live transport or hardware control
is implemented by this feature.
