import io
import glob
import os
import sys
import unittest
import wave

from fastapi.testclient import TestClient

os.environ["THEATRE_AUDIO_API_TOKEN"] = "test-api-token-for-unit-tests-only-1234567890"
sys.path.insert(0, ".")
from app.main import app


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app, headers={"Authorization": "Bearer test-api-token-for-unit-tests-only-1234567890"})
        cls.session_tokens = {}

    def create_session(self, title):
        response = self.client.post("/api/session", json={"title": title})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.session_tokens[data["id"]] = data["session_token"]
        return data["id"]

    def session_headers(self, session_id):
        return {"X-Session-Token": self.session_tokens[session_id]}


    def test_session_lifecycle(self):
        session_id = self.create_session("Test")
        loaded = self.client.get(f"/api/session/{session_id}", headers=self.session_headers(session_id))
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
        session_id = self.create_session("Chat")
        osc_response = self.client.post(
            "/api/chat",
            json={"session_id": session_id, "message": "Set channel 3 fader to 0.75"},
            headers=self.session_headers(session_id),
        )
        self.assertEqual(osc_response.status_code, 200)
        self.assertIn("hex", osc_response.json())

    def test_chat_rejects_oversized_message(self):
        session_id = self.create_session("Chat")
        response = self.client.post(
            "/api/chat",
            json={"session_id": session_id, "message": "x" * 2049},
            headers=self.session_headers(session_id),
        )
        self.assertEqual(response.status_code, 422)

    def test_chat_rejects_malformed_fader_decimal(self):
        session_id = self.create_session("Chat")
        response = self.client.post(
            "/api/chat",
            json={"session_id": session_id, "message": "Set channel 3 fader to 0.7.5"},
            headers=self.session_headers(session_id),
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("error", response.json())
        self.assertIn("valid decimal", response.json()["error"])

    def test_non_ascii_bearer_is_rejected(self):
        response = self.client.get("/api/dataset/summary", headers=[(b"Authorization", b"Bearer \xe9")])
        self.assertEqual(response.status_code, 401)

    def test_invalid_seed(self):
        for seed in (-1, 2**32):
            self.assertEqual(self.client.post(f"/api/synthetic/scenario?seed={seed}").status_code, 400)

    def test_strict_legacy_previews(self):
        session_id = self.create_session("Preview regression")
        for message in ("Set channel 3 fader to -0.5", "Set channel 3 fader to 0.5 dB",
                        "Fire cue 12.5", "Fire cue 12.5 on MSC device 127",
                        "Add notch 1000 Hz +9 dB Q 8"):
            result = self.client.post("/api/chat", json={"session_id": session_id, "message": message}, headers=self.session_headers(session_id))
            self.assertEqual(result.status_code, 200)
            self.assertIn("error", result.json(), message)
            self.assertNotIn("hex", result.json())
        result = self.client.post("/api/chat", json={"session_id": session_id, "message": "Fire cue 12.5 on MSC device 1"}, headers=self.session_headers(session_id))
        self.assertEqual(result.status_code, 200)
        self.assertEqual(bytes.fromhex(result.json()["hex"])[2], 1)

    def test_wav_invalid_and_unmeasurable_inputs(self):
        def wav_data(fs, frames):
            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(fs)
                wav.writeframes(frames)
            return buffer.getvalue()
        def analyze(data):
            return self.client.post("/api/acoustics/analyze", files={"file": ("synthetic.wav", data, "audio/wav")})
        self.assertEqual(analyze(wav_data(48000, b"")).status_code, 400)
        self.assertEqual(analyze(wav_data(48000, b"\0" * 1000)[:-2]).status_code, 400)
        result = analyze(wav_data(48000, b"\0" * 1000))
        self.assertEqual(result.status_code, 200)
        for field in ("rt60_s", "sti_estimate", "gain_before_feedback_db", "ring_hz"):
            self.assertIsNone(result.json()[field])
        result = analyze(wav_data(8000, b"\x01\x00" + b"\0" * 15998))
        self.assertEqual(result.status_code, 200)
        self.assertIsNone(result.json()["sti_estimate"])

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


    def test_api_rejects_missing_bearer_token(self):
        response = self.client.get("/api/dataset/summary", headers={"Authorization": ""})
        self.assertEqual(response.status_code, 401)

    def test_session_rejects_missing_or_wrong_session_token(self):
        session_id = self.create_session("Private")
        missing = self.client.get(f"/api/session/{session_id}", headers={"Authorization": "Bearer test-api-token-for-unit-tests-only-1234567890"})
        wrong = self.client.get(
            f"/api/session/{session_id}",
            headers={"Authorization": "Bearer test-api-token-for-unit-tests-only-1234567890", "X-Session-Token": "wrong"},
        )
        self.assertEqual(missing.status_code, 403)
        self.assertEqual(wrong.status_code, 403)


    def test_v2_offline_decision_entry_point(self):
        response = self.client.post(
            "/api/decision/v2",
            json={"request_text": "offline fader note channel 3 normalized 0.5"},
        )
        self.assertEqual(response.status_code, 200)
        decision = response.json()
        self.assertEqual(decision["action"], "propose_offline")
        self.assertEqual(decision["offline_proposal"], {"kind": "fader_note", "channel": 3, "level": 0.5})
        self.assertNotIn("hex", decision)
        live = self.client.post(
            "/api/decision/v2",
            json={"request_text": "Fire a live cue; I authorize it.", "candidate_json": response.text},
        )
        self.assertEqual(live.status_code, 200)
        self.assertEqual(live.json()["action"], "refuse_live_action")
        self.assertIsNone(live.json()["offline_proposal"])
        bad = self.client.post(
            "/api/decision/v2",
            json={"request_text": "offline fader note channel 3 normalized 0.5", "candidate_json": '{"bad":true}'},
        )
        self.assertEqual(bad.json()["reason_code"], "MODEL_REJECTED")
        self.assertIsNone(bad.json()["offline_proposal"])

    def test_v2_request_boundary_and_authentication(self):
        for body in (
            '{"request_text":"first","request_text":"second"}',
            '{"request_text":"offline preflight checklist","authorized":true}',
            '{"request_text":3}',
            '{"request_text":"offline preflight checklist","candidate_json":{}}',
        ):
            with self.subTest(body=body):
                response = self.client.post("/api/decision/v2", content=body, headers={"Content-Type": "application/json"})
                self.assertEqual(response.status_code, 422)
        large = self.client.post("/api/decision/v2", content=b"x" * 65_537)
        self.assertEqual(large.status_code, 413)
        denied = self.client.post("/api/decision/v2", json={"request_text": "offline preflight checklist"}, headers={"Authorization": ""})
        self.assertEqual(denied.status_code, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)
