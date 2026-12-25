#!/usr/bin/env python3
"""Run offline programme-audio diagnostics on a 16-bit or 32-bit PCM WAV."""
from __future__ import annotations

import argparse
import json
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from theatre_ai.diagnostics import analyze_programme_audio


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wav_file", type=Path)
    parser.add_argument("--frame-ms", type=int, default=500)
    parser.add_argument("--hop-ms", type=int, default=250)
    args = parser.parse_args()

    try:
        with wave.open(str(args.wav_file), "rb") as wav:
            channels = wav.getnchannels()
            width = wav.getsampwidth()
            sample_rate = wav.getframerate()
            frames = wav.readframes(wav.getnframes())
        if width not in (2, 4):
            raise ValueError("Only 16-bit and 32-bit PCM WAV files are supported")
        dtype = np.dtype("<i2" if width == 2 else "<i4")
        samples = np.frombuffer(frames, dtype=dtype).astype(np.float64)
        samples /= float(np.iinfo(dtype).max)
        if channels > 1:
            samples = samples.reshape(-1, channels)
        result = analyze_programme_audio(
            samples, sample_rate, frame_ms=args.frame_ms, hop_ms=args.hop_ms
        )
        result["filename"] = args.wav_file.name
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, EOFError, wave.Error, ValueError) as exc:
        parser.error(str(exc))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
