import unittest

import numpy as np

from theatre_ai.feedback import (
    magnitude_spectrogram,
    ninos2t_persistence_scores,
    rank_temporal_candidates,
)


class TemporalPersistenceTests(unittest.TestCase):
    def test_constant_magnitude_persists_at_one(self):
        magnitudes = np.ones((3, 96), dtype=float)
        scores = ninos2t_persistence_scores(magnitudes, window_frames=32)
        self.assertEqual(scores.shape, (3, 65))
        np.testing.assert_allclose(scores, 1.0, atol=1e-12)

    def test_prefix_sum_scores_match_direct_window_reference(self):
        rng = np.random.default_rng(23)
        magnitudes = rng.random((4, 48))
        window_frames = 9
        windows = np.lib.stride_tricks.sliding_window_view(
            magnitudes, window_shape=window_frames, axis=1
        )
        norm2 = np.sqrt(np.sum(np.square(windows), axis=-1))
        norm4 = np.power(np.sum(np.power(windows, 4), axis=-1), 0.25)
        expected = (norm2 / norm4 - 1.0) / (window_frames ** 0.25 - 1.0)
        actual = ninos2t_persistence_scores(magnitudes, window_frames=window_frames)
        np.testing.assert_allclose(actual, np.clip(expected, 0.0, 1.0), atol=1e-12)

    def test_single_frame_transient_scores_zero(self):
        magnitudes = np.zeros((1, 32), dtype=float)
        magnitudes[0, 15] = 1.0
        scores = ninos2t_persistence_scores(magnitudes, window_frames=32)
        self.assertEqual(scores.shape, (1, 1))
        self.assertAlmostEqual(float(scores[0, 0]), 0.0, places=12)

    def test_all_zero_window_uses_documented_zero_convention(self):
        scores = ninos2t_persistence_scores(np.zeros((2, 40)), window_frames=16)
        np.testing.assert_array_equal(scores, np.zeros((2, 25)))

    def test_scores_are_bounded_for_varied_windows(self):
        rng = np.random.default_rng(7)
        magnitudes = rng.random((8, 120))
        scores = ninos2t_persistence_scores(magnitudes, window_frames=32)
        self.assertTrue(np.all(scores >= 0.0))
        self.assertTrue(np.all(scores <= 1.0))

    def test_ranker_returns_top_bins_without_thresholding(self):
        scores = np.array([[0.1, 0.2], [0.9, 0.4], [0.3, 0.8]])
        ranked = rank_temporal_candidates(
            scores, np.array([100.0, 1000.0, 4000.0]), window_frames=4, top_k=2
        )
        self.assertEqual(ranked[0][0]["frequency_hz"], 1000.0)
        self.assertEqual(ranked[1][0]["frequency_hz"], 4000.0)
        self.assertEqual(ranked[0][0]["window_end_frame"], 3)

    def test_stft_uses_expected_frequency_bins(self):
        fs = 16000
        t = np.arange(16000) / fs
        samples = np.sin(2 * np.pi * 1000 * t)
        magnitudes, frequencies = magnitude_spectrogram(samples, fs)
        self.assertEqual(magnitudes.shape[0], frequencies.size)
        self.assertAlmostEqual(float(frequencies[np.argmax(magnitudes[:, 0])]), 1000, delta=20)
        self.assertEqual(magnitudes.shape[1], 47)

    def test_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            ninos2t_persistence_scores(np.ones((10, 10)), window_frames=1)
        with self.assertRaises(ValueError):
            ninos2t_persistence_scores(np.ones((10, 10)), window_frames=11)
        with self.assertRaises(ValueError):
            ninos2t_persistence_scores(np.array([[1.0, -1.0]]), window_frames=2)
        with self.assertRaises(ValueError):
            rank_temporal_candidates(np.array([[1.1]]), np.array([100.0]), window_frames=2)
        with self.assertRaises(ValueError):
            magnitude_spectrogram(np.zeros(10), 16000)
        with self.assertRaises(ValueError):
            magnitude_spectrogram(np.zeros(2048), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
