"""Offline temporal-persistence screening for possible acoustic howling.

This is an independent implementation of the equation reported in
Mounir et al. (2025), not a copy of the authors' source code. Scores are
candidate evidence only and must not be interpreted as feedback confidence.
"""
from __future__ import annotations

import numpy as np


def magnitude_spectrogram(
    samples: np.ndarray,
    sample_rate_hz: int,
    *,
    frame_duration_s: float = 0.064,
    hop_duration_s: float = 0.020,
) -> tuple[np.ndarray, np.ndarray]:
    """Return a linear-magnitude STFT shaped (frequency_bins, frames).

    Defaults correspond to a 64 ms frame and 20 ms hop (50 frames/s), matching
    the time scale of the 16 kHz / 1024-sample example in the paper. At other
    sample rates, frame and hop sample counts scale with sample_rate_hz.
    """
    audio = np.asarray(samples, dtype=np.float64)
    if audio.ndim != 1 or audio.size == 0:
        raise ValueError("samples must be a non-empty mono array")
    if not np.isfinite(audio).all():
        raise ValueError("samples must all be finite")
    if sample_rate_hz <= 0:
        raise ValueError("sample_rate_hz must be positive")
    if frame_duration_s <= 0 or hop_duration_s <= 0 or hop_duration_s > frame_duration_s:
        raise ValueError("frame/hop durations must be positive and hop <= frame")

    frame_length = max(2, round(sample_rate_hz * frame_duration_s))
    hop_length = max(1, round(sample_rate_hz * hop_duration_s))
    if audio.size < frame_length:
        raise ValueError("recording is shorter than one analysis frame")

    frame_views = np.lib.stride_tricks.sliding_window_view(audio, frame_length)[::hop_length]
    window = np.hanning(frame_length)
    spectrum = np.fft.rfft(frame_views * window[np.newaxis, :], axis=1)
    magnitudes = np.abs(spectrum).T
    frequencies = np.fft.rfftfreq(frame_length, d=1.0 / sample_rate_hz)
    return magnitudes, frequencies


def ninos2t_persistence_scores(
    magnitude_spectrogram: np.ndarray,
    *,
    window_frames: int,
) -> np.ndarray:
    """Compute normalized L2/L4 inverse-sparsity scores for each bin/window.

    For a temporal magnitude vector x of length Q:
        score = (||x||_2 / ||x||_4 - 1) / (Q**0.25 - 1)

    Output shape is (frequency_bins, frames - Q + 1). A score near 1 indicates
    similar magnitude across the full temporal window; a score near 0 indicates
    energy concentrated in one or very few frames. This is not a feedback
    probability: music and sustained effects can also be temporally persistent.

    The paper does not define all-zero-window behavior. This implementation
    explicitly assigns zero to an all-zero window.
    """
    magnitudes = np.asarray(magnitude_spectrogram, dtype=np.float64)
    if magnitudes.ndim != 2 or magnitudes.shape[0] < 1:
        raise ValueError("magnitude_spectrogram must be a 2-D (bins, frames) array")
    if not np.isfinite(magnitudes).all():
        raise ValueError("magnitude_spectrogram must contain only finite values")
    if np.any(magnitudes < 0):
        raise ValueError("magnitude_spectrogram cannot contain negative magnitudes")
    if not isinstance(window_frames, int) or window_frames < 2:
        raise ValueError("window_frames must be an integer >= 2")
    if magnitudes.shape[1] < window_frames:
        raise ValueError("not enough frames for the requested temporal window")

    # Prefix sums keep memory proportional to bins × frames instead of
    # materializing bins × windows × window_frames for long recordings.
    squared = np.square(magnitudes)
    fourth = np.square(squared)
    prefix2 = np.pad(np.cumsum(squared, axis=1), ((0, 0), (1, 0)))
    prefix4 = np.pad(np.cumsum(fourth, axis=1), ((0, 0), (1, 0)))
    window_sum2 = prefix2[:, window_frames:] - prefix2[:, :-window_frames]
    window_sum4 = prefix4[:, window_frames:] - prefix4[:, :-window_frames]
    norm2 = np.sqrt(np.maximum(window_sum2, 0.0))
    norm4 = np.power(np.maximum(window_sum4, 0.0), 0.25)
    ratio = np.zeros_like(norm2)
    nonzero = norm4 > 0
    ratio[nonzero] = norm2[nonzero] / norm4[nonzero]
    scores = np.zeros_like(ratio)
    scores[nonzero] = (ratio[nonzero] - 1.0) / (window_frames ** 0.25 - 1.0)
    return np.clip(scores, 0.0, 1.0)


def rank_temporal_candidates(
    scores: np.ndarray,
    frequencies_hz: np.ndarray,
    *,
    window_frames: int,
    top_k: int = 1,
) -> list[list[dict[str, float | int]]]:
    """Rank the highest persistence-score bins per analysis window.

    No threshold is applied. Scores are not probabilities and candidates are
    not classified as feedback.
    """
    score_array = np.asarray(scores, dtype=np.float64)
    frequencies = np.asarray(frequencies_hz, dtype=np.float64)
    if score_array.ndim != 2 or not np.isfinite(score_array).all():
        raise ValueError("scores must be a finite 2-D array")
    if frequencies.ndim != 1 or frequencies.size != score_array.shape[0]:
        raise ValueError("frequencies_hz must match the score frequency-bin count")
    if not np.isfinite(frequencies).all() or np.any(frequencies < 0):
        raise ValueError("frequencies_hz must be finite and non-negative")
    if np.any(score_array < 0.0) or np.any(score_array > 1.0):
        raise ValueError("scores must be within [0, 1]")
    if not isinstance(window_frames, int) or window_frames < 2:
        raise ValueError("window_frames must be an integer >= 2")
    if not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be an integer >= 1")
    if window_frames < 2:
        raise ValueError("window_frames must be >= 2")

    count = min(top_k, score_array.shape[0])
    ranked: list[list[dict[str, float | int]]] = []
    for score_frame in range(score_array.shape[1]):
        indices = np.argsort(score_array[:, score_frame])[-count:][::-1]
        ranked.append([
            {
                "frequency_bin": int(index),
                "frequency_hz": float(frequencies[index]),
                "persistence_score": float(score_array[index, score_frame]),
                "window_start_frame": int(score_frame),
                "window_end_frame": int(score_frame + window_frames - 1),
            }
            for index in indices
        ])
    return ranked
