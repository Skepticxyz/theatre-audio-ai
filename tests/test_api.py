import io
import glob
import os
import sys
import unittest
import wave

from fastapi.testclient import TestClient

sys.path.insert(0, ".")
from app.main import app


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_session_lifecycle(self):
        created = self.client.post("/api/session", json={"title": "Test"})
        self.assertEqual(created.status_code, 200)
        session_id = created.json()["id"]
        loaded = self.client.get(f"/api/session/{session_id}")
        self.assertEqual(loaded.status_code, 200)
        self.assertEqual(loaded.json()["title"], "Test")

    def test_osc_validation_and_hex(self):
        response = self.client.post(
            "/api/osc/encode",
            json={"address": "/ch/03/mix/fader", "args": [0.75]},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("3f 40 00 00", response.json()["hex"])

    def test_osc_rejects_unknown_address(self):
        response = self.client.post(
            "/api/osc/encode",
            json={"address": "/ch/99/mix/fader", "args": [0.75]},
        )
        self.assertEqual(response.status_code, 400)

    def test_msc_build(self):
        response = self.client.post(
            "/api/msc/build",
            json={"command": "GO", "device_id": 1, "cue": "12.5"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["hex"].startswith("f0"))

    def test_eq_guardrails(self):
        response = self.client.post(
            "/api/equalization/notch",
            json={"cuts": [{"freq_hz": 1000, "gain_db": -25, "q": 1}]},
        )
        self.assertEqual(response.status_code, 200)
        cut = response.json()["cuts"][0]
        self.assertGreaterEqual(cut["gain_db"], -9)
        self.assertGreaterEqual(cut["q"], 4)

    def test_chat_actions(self):
        created = self.client.post("/api/session", json={"title": "Chat"})
        session_id = created.json()["id"]
        osc_response = self.client.post(
            "/api/chat",
            json={"session_id": session_id, "message": "Set channel 3 fader to 0.75"},
        )
        self.assertEqual(osc_response.status_code, 200)
        self.assertIn("hex", osc_response.json())

    def test_chat_rejects_oversized_message(self):
        created = self.client.post("/api/session", json={"title": "Chat"})
        response = self.client.post(
            "/api/chat",
            json={"session_id": created.json()["id"], "message": "x" * 2049},
        )
        self.assertEqual(response.status_code, 422)

    def test_chat_rejects_malformed_fader_decimal(self):
        created = self.client.post("/api/session", json={"title": "Chat"})
        response = self.client.post(
            "/api/chat",
            json={"session_id": created.json()["id"], "message": "Set channel 3 fader to 0.7.5"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("error", response.json())
        self.assertIn("valid decimal", response.json()["error"])

    def test_synthetic_scenario(self):
        response = self.client.post("/api/synthetic/scenario?rt60=1.2&seed=1")
        self.assertEqual(response.status_code, 200)
        self.assertIn("ring_hz", response.json())

    def test_wav_analysis(self):
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(48000)
            wav.writeframes(b"\x00\x00" * 4800)
        buffer.seek(0)
        response = self.client.post(
            "/api/acoustics/analyze",
            files={"file": ("silence.wav", buffer.getvalue(), "audio/wav")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["filename"], "silence.wav")

    def test_attached_wav_fixture_set(self):
        fixture_paths = sorted(glob.glob("tests/fixtures/wav/*.wav"))
        self.assertEqual(len(fixture_paths), 5)
        for path in fixture_paths:
            with open(path, "rb") as wav_file:
                response = self.client.post(
                    "/api/acoustics/analyze",
                    files={"file": (os.path.basename(path), wav_file, "audio/wav")},
                )
            self.assertEqual(response.status_code, 200, os.path.basename(path))
            result = response.json()
            self.assertEqual(result["channels"], 2)
            self.assertEqual(result["sample_rate_hz"], 44100)
            self.assertGreater(result["duration_s"], 0)

    def test_virtual_theater_dataset_summary(self):
        response = self.client.get("/api/dataset/summary")
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["rows"], 5000)
        self.assertEqual(len(result["columns"]), 15)
        self.assertEqual(set(result["categorical_distributions"]), {
            "Emotion", "Gesture_Type", "Interaction"
        })
        self.assertIn("actor identity", result["modeling_warning"])

    def test_virtual_theater_dataset_rows(self):
        response = self.client.get("/api/dataset/rows?offset=0&limit=5")
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["total"], 5000)
        self.assertEqual(len(result["rows"]), 5)


    def test_osc_decode_roundtrip_and_rejects_oversized_payload(self):
        encoded = self.client.post(
            "/api/osc/encode",
            json={"address": "/ch/03/mix/fader", "args": [0.75]},
        )
        decoded = self.client.post(
            "/api/osc/decode",
            json={"hex": encoded.json()["hex"]},
        )
        self.assertEqual(decoded.status_code, 200)
        self.assertEqual(decoded.json()["address"], "/ch/03/mix/fader")

        oversized = self.client.post(
            "/api/osc/decode",
            json={"hex": "00" * 2049},
        )
        self.assertEqual(oversized.status_code, 422)

    def test_osc_decode_rejects_malformed_frame(self):
        response = self.client.post("/api/osc/decode", json={"hex": "00000000"})
        self.assertEqual(response.status_code, 400)

    def test_eq_rejects_unbounded_or_unsafe_cuts(self):
        too_many = self.client.post(
            "/api/equalization/notch",
            json={"cuts": [{"freq_hz": 1000, "gain_db": -9, "q": 8}] * 7},
        )
        self.assertEqual(too_many.status_code, 422)

        boost = self.client.post(
            "/api/equalization/notch",
            json={"cuts": [{"freq_hz": 1000, "gain_db": 3, "q": 8}]},
        )
        self.assertEqual(boost.status_code, 422)


if __name__ == "__main__":
    unittest.main(verbosity=2)
