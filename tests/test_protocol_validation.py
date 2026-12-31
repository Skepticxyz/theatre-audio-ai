import struct
import unittest

from theatre_ai import osc, msc


class ProtocolValidationTests(unittest.TestCase):
    def test_osc_rejects_nonfinite_floats(self):
        for value in (float("nan"), float("inf"), -float("inf")):
            with self.assertRaises(ValueError):
                osc.encode("/a", value)
            with self.assertRaises(ValueError):
                osc.decode(b"/a\0\0,f\0\0" + struct.pack(">f", value))
        with self.assertRaises(ValueError):
            osc.encode("/a", 1e300)

    def test_osc_rejects_nul_and_nonzero_padding(self):
        with self.assertRaises(ValueError):
            osc.encode("/a\x00x", 1)
        with self.assertRaises(ValueError):
            osc.encode("/a", "a\0b")
        with self.assertRaises(ValueError):
            osc.decode(b"/a\0X,\0\0\0")
        self.assertEqual(osc.decode(osc.encode("/a", "safe")), ("/a", ["safe"]))

    def test_msc_rejects_malformed_cue_identifiers(self):
        for cue in (".", "..", "1..2", "1.", ".1", ""):
            with self.subTest(cue=cue), self.assertRaises(ValueError):
                msc.build("GO", cue=cue)
        with self.assertRaises(ValueError):
            msc.build("GO", cue_list="2")
        self.assertTrue(msc.build("GO", cue="1.2.3", cue_list="4.5"))
