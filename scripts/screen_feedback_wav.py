#!/usr/bin/env python3
"""Screen a PCM WAV for temporal narrowband persistence; does not confirm feedback."""
from __future__ import annotations

import argparse
import json
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from theatre_ai.feedback import (
    magnitude_spectrogram,
    ninos2t_persistence_scores,
    rank_temporal_candidates,
)


def read_pcm_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wav:
        channels = wav.getnchannels()
        width = wav.getsampwidth()
        sample_rate = wav.getframerate()
        frames = wav.readframes(wav.getnframes())
    if width not in (2, 4):
        raise ValueError("Only 16-bit and 32-bit PCM WAV files are supported")
    dtype = np.dtype("<i2" if width == 2 else "<i4")
    samples = np.frombuffer(frames, dtype=dtype).astype(np.float64)
    samples /= float(np.iinfo(dtype).max)
    return samples.reshape(-1, channels), sample_rate


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wav_file", type=Path)
    parser.add_argument("--window-frames", type=int, default=32)
    parser.add_argument("--top-k", type=int, default=3)
    args = parser.parse_args()

    try:
        samples, sample_rate = read_pcm_wav(args.wav_file)
        channel_results = []
        for channel_index in range(samples.shape[1]):
            magnitudes, frequencies = magnitude_spectrogram(samples[:, channel_index], sample_rate)
            scores = ninos2t_persistence_scores(
                magnitudes, window_frames=args.window_frames
            )
            ranked = rank_temporal_candidates(
                scores, frequencies, window_frames=args.window_frames, top_k=args.top_k
            )
            channel_results.append({
                "channel": channel_index + 1,
                "analysis_frames": int(magnitudes.shape[1]),
                "persistence_windows": int(scores.shape[1]),
                "top_candidates_by_window": ranked,
            })
        print(json.dumps({
            "filename": args.wav_file.name,
            "sample_rate_hz": sample_rate,
            "duration_s": round(samples.shape[0] / sample_rate, 3),
            "window_frames": args.window_frames,
            "frame_duration_s": 0.064,
            "hop_duration_s": 0.020,
            "analysis_scope": "temporal_persistence_screening_only",
            "feedback_assessment": "not_confirmed",
            "score_is_probability": False,
            "channels": channel_results,
            "limitations": [
                "Temporal persistence is evidence of a sustained narrowband component, not proof of acoustic feedback.",
                "Music and sustained effects can also score highly; the published study reports substantially weaker early-detection performance for music.",
                "This tool does not generate EQ settings or transmit control commands.",
            ],
        }, indent=2))
        return 0
    except (OSError, EOFError, wave.Error, ValueError) as exc:
        parser.error(str(exc))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
