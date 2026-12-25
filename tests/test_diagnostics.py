import unittest

import numpy as np

from theatre_ai.diagnostics import analyze_programme_audio


class ProgrammeAudioDiagnosticsTests(unittest.TestCase):
    def test_finds_persistent_tone_without_claiming_feedback(self):
        fs = 48000
        t = np.arange(fs * 2) / fs
        audio = 0.1 * np.sin(2 * np.pi * 1000 * t)
        result = analyze_programme_audio(audio, fs)
        peaks = result["channel_results"][0]["narrowband_peak_candidates"]
        self.assertTrue(peaks)
        self.assertAlmostEqual(peaks[0]["frequency_hz"], 1000, delta=3)
        self.assertEqual(peaks[0]["classification"], "persistent_narrowband_peak")
        self.assertEqual(result["feedback_assessment"], "not_confirmed")

    def test_reports_clipping_and_keeps_stereo_channels_separate(self):
        audio = np.zeros((4800, 2), dtype=float)
        audio[100, 0] = 1.0
        audio[:, 1] = 0.1
        result = analyze_programme_audio(audio, 48000)
        self.assertEqual(result["channels"], 2)
        self.assertEqual(result["channel_results"][0]["clipped_samples"], 1)
        self.assertEqual(result["channel_results"][1]["clipped_samples"], 0)

    def test_short_recording_marks_peaks_as_single_frame(self):
        fs = 48000
        t = np.arange(4800) / fs
        result = analyze_programme_audio(0.1 * np.sin(2 * np.pi * 1000 * t), fs)
        self.assertEqual(result["frames_analyzed_per_channel"], 1)
        peaks = result["channel_results"][0]["narrowband_peak_candidates"]
        self.assertTrue(all(p["classification"] == "single_frame_peak" for p in peaks))

    def test_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            analyze_programme_audio(np.zeros(32), 48000)
        with self.assertRaises(ValueError):
            analyze_programme_audio(np.zeros(480), 1000)
        with self.assertRaises(ValueError):
            analyze_programme_audio(np.array([0.0, np.nan] * 40), 48000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
