import unittest

from theatre_ai.equipment import (
    ControlInterfaceCapability, EQBandCapability, EquipmentProfile,
    PortCapability, PortDirection, SignalFlowConnection, SignalFlowGraph,
    VerificationStatus, validate_equipment_profile, validate_signal_flow,
)


def console_profile():
    return EquipmentProfile(
        equipment_id="console", manufacturer="Example", model="Digital Console X",
        category="digital_mixer", verification_status=VerificationStatus.VERIFIED,
        hardware_revision="A", firmware_version="1.2.3", manual_revision="Reference Guide 1.2",
        source_urls=("https://manufacturer.example/manual.pdf",),
        ports=(
            PortCapability("dante_out", PortDirection.OUTPUT, "dante", "ethernet", 64, (48000, 96000), (24,), "Dante"),
            PortCapability("analog_in", PortDirection.INPUT, "analog", "XLR", 16),
        ),
        eq_bands=(EQBandCapability("input_peq", ("bell", "low_shelf", "high_shelf"), 20, 20000, -18, 18, 0.3, 20),),
        control_interfaces=(ControlInterfaceCapability("OSC", "https://manufacturer.example/control.pdf", True, True, ("1.2.3",), True),),
    )


def dsp_profile():
    return EquipmentProfile(
        equipment_id="dsp", manufacturer="Example", model="DSP Y", category="dsp",
        verification_status=VerificationStatus.PARTIAL,
        ports=(
            PortCapability("network_in", PortDirection.INPUT, "dante", "ethernet", 64, (48000,), (24,), "Dante"),
            PortCapability("network_out", PortDirection.OUTPUT, "dante", "ethernet", 64, (48000,), (24,), "Dante"),
        ),
    )


class EquipmentProfileTests(unittest.TestCase):
    def test_verified_profile_requires_source_and_manual_revision(self):
        profile = EquipmentProfile("x", "A", "B", "mixer", VerificationStatus.VERIFIED)
        codes = {issue.code for issue in validate_equipment_profile(profile)}
        self.assertIn("verified_without_sources", codes)
        self.assertIn("verified_without_manual_revision", codes)

    def test_profile_rejects_unsafe_write_without_operator_approval(self):
        profile = EquipmentProfile(
            "x", "A", "B", "mixer",
            control_interfaces=(ControlInterfaceCapability("OSC", "https://example.com/docs", True, True, (), False),),
        )
        self.assertIn("unsafe_write_interface", {i.code for i in validate_equipment_profile(profile)})

    def test_valid_direct_connection(self):
        graph = SignalFlowGraph(
            devices=(console_profile(), dsp_profile()),
            connections=(SignalFlowConnection("console", "dante_out", "dsp", "network_in", 32, 48000),),
        )
        self.assertEqual(validate_signal_flow(graph), [])

    def test_rejects_wrong_direction_and_transport(self):
        graph = SignalFlowGraph(
            devices=(console_profile(), dsp_profile()),
            connections=(SignalFlowConnection("console", "analog_in", "dsp", "network_in"),),
        )
        codes = {issue.code for issue in validate_signal_flow(graph)}
        self.assertIn("source_not_output", codes)
        self.assertIn("transport_mismatch", codes)

    def test_rejects_unsupported_sample_rate_and_channel_count(self):
        graph = SignalFlowGraph(
            devices=(console_profile(), dsp_profile()),
            connections=(SignalFlowConnection("console", "dante_out", "dsp", "network_in", 65, 96000),),
        )
        codes = {issue.code for issue in validate_signal_flow(graph)}
        self.assertIn("channel_capacity_exceeded", codes)
        self.assertIn("unsupported_sample_rate", codes)

    def test_missing_device_is_reported(self):
        graph = SignalFlowGraph(
            devices=(console_profile(),),
            connections=(SignalFlowConnection("console", "missing", "ghost", "in"),),
        )
        self.assertIn("unknown_device", {i.code for i in validate_signal_flow(graph)})

    def test_cycles_are_warnings_not_errors(self):
        a = EquipmentProfile("a", "Example", "A", "mixer", ports=(
            PortCapability("out", PortDirection.OUTPUT, "dante", "ethernet", 2, (48000,)),
            PortCapability("in", PortDirection.INPUT, "dante", "ethernet", 2, (48000,)),
        ))
        b = EquipmentProfile("b", "Example", "B", "dsp", ports=(
            PortCapability("out", PortDirection.OUTPUT, "dante", "ethernet", 2, (48000,)),
            PortCapability("in", PortDirection.INPUT, "dante", "ethernet", 2, (48000,)),
        ))
        graph = SignalFlowGraph(
            devices=(a, b),
            connections=(
                SignalFlowConnection("a", "out", "b", "in", 2, 48000),
                SignalFlowConnection("b", "out", "a", "in", 2, 48000),
            ),
        )
        issues = validate_signal_flow(graph)
        self.assertEqual([i.severity for i in issues], ["warning"])
        self.assertEqual(issues[0].code, "signal_flow_cycle")


if __name__ == "__main__":
    unittest.main(verbosity=2)
