"""Offline diagnostics for ordinary programme audio, not room impulse responses.

The detector reports narrowband spectral candidates. It deliberately does not
label them as confirmed feedback or generate/apply EQ changes.
"""
from __future__ import annotations

import numpy as np
from scipy.signal import find_peaks


def _dbfs(amplitude: float) -> float:
    return float(20.0 * np.log10(max(float(amplitude), 1e-12)))


def _cluster_peaks(observations, frame_count, frequency_tolerance_hz):
    """Group nearby per-frame peaks and calculate how consistently they recur."""
    clusters = []
    for frame_index, frequency, prominence, level in observations:
        match = None
        for cluster in clusters:
            center = float(np.median(cluster["frequencies"]))
            tolerance = max(frequency_tolerance_hz, center * 0.01)
            if abs(frequency - center) <= tolerance:
                match = cluster
                break
        if match is None:
            match = {"frequencies": [], "prominences": [], "levels": [], "frames": set()}
            clusters.append(match)
        match["frequencies"].append(float(frequency))
        match["prominences"].append(float(prominence))
        match["levels"].append(float(level))
        match["frames"].add(int(frame_index))

    results = []
    for cluster in clusters:
        hits = len(cluster["frames"])
        persistence = hits / frame_count if frame_count > 1 else None
        if frame_count == 1:
            classification = "single_frame_peak"
        elif persistence >= 0.6:
            classification = "persistent_narrowband_peak"
        else:
            classification = "intermittent_narrowband_peak"
        results.append({
            "frequency_hz": round(float(np.median(cluster["frequencies"])), 1),
            "prominence_db": round(float(np.median(cluster["prominences"])), 1),
            "level_dbfs": round(float(np.median(cluster["levels"])), 1),
            "frames_present": hits,
            "frames_analyzed": frame_count,
            "persistence_ratio": None if persistence is None else round(persistence, 3),
            "classification": classification,
        })
    return sorted(
        results,
        key=lambda item: (
            -1.0 if item["persistence_ratio"] is None else -item["persistence_ratio"],
            -item["prominence_db"],
        ),
    )[:8]


def analyze_programme_audio(
    samples: np.ndarray,
    sample_rate_hz: int,
    *,
    frame_ms: int = 500,
    hop_ms: int = 250,
    min_peak_prominence_db: float = 10.0,
    clipping_threshold: float = 0.999,
) -> dict:
    """Analyze normalized mono or multichannel programme audio without modifying it.

    samples must be numeric PCM scaled approximately to [-1, 1]. A 2-D array
    is interpreted as (frames, channels).
    """
    audio = np.asarray(samples, dtype=np.float64)
    if audio.ndim == 1:
        audio = audio[:, np.newaxis]
    if audio.ndim != 2 or audio.shape[0] < 64 or audio.shape[1] < 1:
        raise ValueError("audio must contain at least 64 frames and one channel")
    if not 8000 <= int(sample_rate_hz) <= 384000:
        raise ValueError("sample_rate_hz must be between 8000 and 384000")
    if not np.isfinite(audio).all():
        raise ValueError("audio samples must all be finite")
    if frame_ms < 20 or hop_ms < 1 or hop_ms > frame_ms:
        raise ValueError("frame_ms must be >= 20 and hop_ms must be 1..frame_ms")
    if min_peak_prominence_db <= 0:
        raise ValueError("min_peak_prominence_db must be positive")
    if not 0.0 < clipping_threshold <= 1.0:
        raise ValueError("clipping_threshold must be in (0, 1]")

    frame_length = min(audio.shape[0], max(64, round(sample_rate_hz * frame_ms / 1000)))
    hop_length = max(1, round(sample_rate_hz * hop_ms / 1000))
    starts = list(range(0, audio.shape[0] - frame_length + 1, hop_length))
    if not starts or starts[-1] != audio.shape[0] - frame_length:
        starts.append(audio.shape[0] - frame_length)
    window = np.hanning(frame_length)
    window_sum = max(float(window.sum()), 1e-12)
    fft_size = 1 << (frame_length - 1).bit_length()
    frequencies = np.fft.rfftfreq(fft_size, d=1.0 / sample_rate_hz)
    frequency_resolution = sample_rate_hz / fft_size
    high_frequency = min(12000.0, sample_rate_hz / 2.0)

    channel_results = []
    for channel_index in range(audio.shape[1]):
        channel = audio[:, channel_index]
        peak = float(np.max(np.abs(channel)))
        rms = float(np.sqrt(np.mean(np.square(channel))))
        clipped = int(np.count_nonzero(np.abs(channel) >= clipping_threshold))
        observations = []

        for frame_index, start in enumerate(starts):
            frame = channel[start:start + frame_length]
            magnitude = 2.0 * np.abs(np.fft.rfft(frame * window, n=fft_size)) / window_sum
            spectrum_dbfs = 20.0 * np.log10(np.maximum(magnitude, 1e-12))
            peak_bins, properties = find_peaks(
                spectrum_dbfs, prominence=min_peak_prominence_db
            )
            prominences = properties.get("prominences", np.array([]))
            candidates = []
            for bin_index, prominence in zip(peak_bins, prominences):
                frequency = float(frequencies[bin_index])
                if 80.0 <= frequency <= high_frequency:
                    candidates.append((
                        float(prominence),
                        frequency,
                        float(spectrum_dbfs[bin_index]),
                    ))
            for prominence, frequency, level in sorted(candidates, reverse=True)[:12]:
                observations.append((frame_index, frequency, prominence, level))

        channel_results.append({
            "channel": channel_index + 1,
            "peak_dbfs": round(_dbfs(peak), 2),
            "rms_dbfs": round(_dbfs(rms), 2),
            "crest_factor_db": round(_dbfs(peak) - _dbfs(rms), 2),
            "clipped_samples": clipped,
            "clipping_ratio": round(clipped / len(channel), 6),
            "dc_offset": round(float(np.mean(channel)), 6),
            "narrowband_peak_candidates": _cluster_peaks(
                observations, len(starts), max(3.0 * frequency_resolution, 2.0)
            ),
        })

    return {
        "analysis_scope": "programme_audio",
        "sample_rate_hz": int(sample_rate_hz),
        "channels": int(audio.shape[1]),
        "duration_s": round(audio.shape[0] / sample_rate_hz, 3),
        "frames_analyzed_per_channel": len(starts),
        "analysis_parameters": {
            "frame_ms": int(frame_ms),
            "hop_ms": int(hop_ms),
            "minimum_peak_prominence_db": float(min_peak_prominence_db),
            "clipping_threshold": float(clipping_threshold),
            "frequency_search_hz": [80.0, high_frequency],
        },
        "channel_results": channel_results,
        "feedback_assessment": "not_confirmed",
        "limitations": [
            "Narrowband spectral peaks are screening candidates, not confirmed acoustic feedback.",
            "A programme recording alone does not establish the live microphone-to-loudspeaker loop or gain-before-feedback.",
            "No EQ settings are generated or applied; an engineer must inspect the source and approve corrective action.",
        ],
    }
