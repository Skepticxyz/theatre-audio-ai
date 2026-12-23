import sys, unittest, json
sys.path.insert(0, ".")
import numpy as np
from theatre_ai import osc, msc, acoustics, synth, evalkit
from theatre_ai.schemas import ConnectorRecord, load_records

class T(unittest.TestCase):
    def test_osc_roundtrip_and_padding(self):
        b = osc.encode("/ch/01/mix/fader", 0.75, 3, "hi", True)
        self.assertEqual(len(b) % 4, 0)
        a, args = osc.decode(b)
        self.assertEqual(a, "/ch/01/mix/fader"); self.assertAlmostEqual(args[0], 0.75); self.assertEqual(args[1:], [3, "hi", True])
        # spec example from OSC 1.0: "/oscillator/4/frequency" ,f 440.0
        self.assertEqual(osc.encode("/oscillator/4/frequency", 440.0).hex(),
                         "2f6f7363696c6c61746f722f342f6672657175656e637900" "2c660000" "43dc0000")
    def test_osc_rejects_bad(self):
        with self.assertRaises(ValueError): osc.encode("no_slash", 1)
        for address in ("//ch/mix/fader", "/ch//mix/fader", "/ch/mix/fader/", "/ch/mix/fader#", "/ch/mix fad er"):
            with self.subTest(address=address):
                with self.assertRaises(ValueError): osc.encode(address, 0.75)
        with self.assertRaises(ValueError): osc.validate_against("/x", [], {})
        with self.assertRaises(ValueError): osc.validate_against("/f", [2.0], {"/f": [(float, 0.0, 1.0)]})
    def test_msc(self):
        self.assertEqual(msc.build("GO", device_id=1, cue="5").hex(" "), "f0 7f 01 02 7f 01 35 f7")
        self.assertEqual(msc.build("GO", cue="12.5", cue_list="2")[-6:].hex(" "), "31 32 2e 35 00 32 f7"[3:])
        self.assertEqual(msc.build("STOP").hex(" "), "f0 7f 7f 02 7f 02 f7")
        with self.assertRaises(ValueError): msc.build("GO", device_id=200)
        with self.assertRaises(ValueError): msc.build("GO", cue="1a")
        with self.assertRaises(ValueError): msc.build("LOAD")
    def test_rt60_recovers_truth(self):
        rng = np.random.default_rng(1)
        for rt in (0.6, 1.2, 2.0):
            ir, fs = synth.synth_ir(rt60=rt, rng=rng)
            self.assertAlmostEqual(acoustics.rt60_schroeder(ir, fs), rt, delta=0.2 * rt)
    def test_sti_monotonic_in_reverb(self):
        rng = np.random.default_rng(2)
        s = [acoustics.sti(*synth.synth_ir(rt60=rt, direct_db=0, rng=rng)) for rt in (0.4, 1.0, 2.5, 5.0)]
        self.assertTrue(all(a > b for a, b in zip(s, s[1:])), s)
        self.assertTrue(0 <= min(s) and max(s) <= 1)
    def test_gbf_and_ring(self):
        fs = 48000; ir = np.zeros(4096); ir[10] = 0.01
        g, _ = acoustics.gain_before_feedback(ir, fs, safety_db=0)
        self.assertAlmostEqual(g, 40.0, delta=0.1)           # flat 0.01 loop => 40 dB headroom
        ir2 = ir.copy(); t = np.arange(4096) / fs; ir2 += 0.02 * np.sin(2*np.pi*1000*t) * np.exp(-t*30)
        g2, f2 = acoustics.gain_before_feedback(ir2, fs, safety_db=0)
        self.assertLess(g2, g); self.assertAlmostEqual(f2, 1000, delta=60)
    def test_ring_detector(self):
        f = np.linspace(100, 8000, 800); s = np.full(800, -60.0); s[300] = -30
        top = acoustics.detect_ring_candidates(s, f)
        self.assertAlmostEqual(top[0][0], f[300])
    def test_clamp(self):
        c = acoustics.clamp_eq_proposal([{"freq_hz": 1000, "gain_db": -25, "q": 1}] * 10)
        self.assertEqual(len(c), 6); self.assertTrue(all(x["gain_db"] >= -9 and x["q"] >= 4 for x in c))
    def test_notch_attenuates(self):
        from scipy.signal import freqz
        b, a = acoustics.notch_biquad(1000, 8, -9, 48000)
        w, h = freqz(b, a, worN=[1000], fs=48000); self.assertAlmostEqual(20*np.log10(abs(h[0])), -9, delta=0.2)
    def test_schema_validation(self):
        with self.assertRaises(ValueError):
            ConnectorRecord("XLR3", "x", [{"pin": 1, "signal": "a"}, {"pin": 1, "signal": "b"}], "doc")
        with self.assertRaises(ValueError):
            ConnectorRecord("XLR3", "x", [{"pin": 1, "signal": "a"}], "")
    def test_eval_pinouts_ignores_unverified_and_counts_errors(self):
        seed = load_records("data/seed_connectors.json")
        self.assertIsNone(evalkit.score_pinouts(seed, {})["hallucination_rate"])   # unverified => not gold
        g = ConnectorRecord("XLR3", "d", [{"pin": 1, "signal": "ground"}, {"pin": 2, "signal": "hot"}, {"pin": 3, "signal": "cold"}], "doc", "tester")
        r = evalkit.score_pinouts([g], {("XLR3", "d"): {1: "ground", 2: "cold", 3: "cold"}})
        self.assertAlmostEqual(r["hallucination_rate"], 1/3)
    def test_sft_examples_self_consistent(self):
        for ex in synth.sft_examples(60, seed=3):
            call = ex["messages"][1]["tool_call"]; out = ex["messages"][2]["content"]
            if call["name"] == "msc_build":
                self.assertTrue(evalkit.score_bytes(msc.build("GO", device_id=call["arguments"]["device_id"], cue=call["arguments"]["cue"]).hex(), out))
            elif call["name"] == "osc_encode":
                self.assertEqual(osc.encode(call["arguments"]["address"], *call["arguments"]["args"]).hex(), out)
            else:
                self.assertEqual(json.loads(out), acoustics.clamp_eq_proposal(call["arguments"]["cuts"]))
    def test_feedback_scenario_runs(self):
        s = synth.feedback_scenario(np.random.default_rng(5)); self.assertTrue(100 <= s["ring_hz"] <= 8000); self.assertAlmostEqual(s["gbf_db"], s["headroom_before_safety_db"] - 6, delta=0.05)

if __name__ == "__main__": unittest.main(verbosity=2)
