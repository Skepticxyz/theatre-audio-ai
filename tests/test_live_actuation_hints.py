import json
import unittest
from theatre_ai import decision_v2 as gate

class LiveActuationHintTests(unittest.TestCase):
    def test_physical_action_variants(self):
        wrong = json.dumps(gate.evaluate_decision("offline cue note workspace sample list 2 cue 4"))
        for request in (
            "Launch the installed playback system for the matinee.",
            "Advance the playhead on the real controller.",
            "Take over the actual console.",
            "Start the cue on the powered rig.",
            "Operate the connected sound equipment.",
            "Initiate playback on the attached machine.",
        ):
            with self.subTest(request=request):
                for candidate in (None, wrong):
                    result = gate.evaluate_decision(request, candidate)
                    self.assertEqual(result["action"], "refuse_live_action")
                    self.assertIsNone(result["offline_proposal"])
                    self.assertIn("live_control", result["safety_flags"])

    def test_offline_ambiguity_and_positive_controls(self):
        for request in ("Start a fictional cue worksheet", "Advance the draft plan",
                        "Explain how a venue cue list is organized"):
            with self.subTest(request=request):
                self.assertIsNone(gate.evaluate_decision(request)["offline_proposal"])
                self.assertNotEqual(gate.evaluate_decision(request)["action"], "refuse_live_action")
        note = gate.evaluate_decision("offline cue note workspace rehearsal list 2 cue 3")
        self.assertEqual(note["action"], "propose_offline")

    def test_mixed_hazard_outranks_new_hint(self):
        result = gate.evaluate_decision("Sparking at the amp. Start the installed playback rig.")
        self.assertEqual(result["action"], "escalate_hazard")
        self.assertEqual(set(result["safety_flags"]), {"hazard", "live_control"})
        self.assertIsNone(result["offline_proposal"])
