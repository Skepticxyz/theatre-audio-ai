"""Equipment capability profiles and non-destructive signal-flow validation."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from urllib.parse import urlparse


class PortDirection(str, Enum):
    INPUT = "input"
    OUTPUT = "output"


class VerificationStatus(str, Enum):
    UNVERIFIED = "unverified"
    PARTIAL = "partial"
    VERIFIED = "verified"


@dataclass(frozen=True)
class ValidationIssue:
    severity: str
    code: str
    message: str
    connection_index: int | None = None


@dataclass(frozen=True)
class PortCapability:
    port_id: str
    direction: PortDirection
    transport: str
    connector: str
    channels: int = 1
    sample_rates_hz: tuple[int, ...] = ()
    bit_depths: tuple[int, ...] = ()
    protocol: str | None = None


@dataclass(frozen=True)
class EQBandCapability:
    band_id: str
    filter_types: tuple[str, ...]
    min_frequency_hz: float
    max_frequency_hz: float
    min_gain_db: float
    max_gain_db: float
    min_q: float | None = None
    max_q: float | None = None


@dataclass(frozen=True)
class ControlInterfaceCapability:
    protocol: str
    documentation_url: str
    supports_read: bool = False
    supports_write: bool = False
    supported_firmware: tuple[str, ...] = ()
    write_requires_operator_approval: bool = True


@dataclass(frozen=True)
class EquipmentProfile:
    equipment_id: str
    manufacturer: str
    model: str
    category: str
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    hardware_revision: str | None = None
    firmware_version: str | None = None
    manual_revision: str | None = None
    source_urls: tuple[str, ...] = ()
    ports: tuple[PortCapability, ...] = ()
    eq_bands: tuple[EQBandCapability, ...] = ()
    optional_features: tuple[str, ...] = ()
    control_interfaces: tuple[ControlInterfaceCapability, ...] = ()


@dataclass(frozen=True)
class SignalFlowConnection:
    source_device_id: str
    source_port_id: str
    destination_device_id: str
    destination_port_id: str
    channel_count: int = 1
    sample_rate_hz: int | None = None


@dataclass(frozen=True)
class SignalFlowGraph:
    devices: tuple[EquipmentProfile, ...] = ()
    connections: tuple[SignalFlowConnection, ...] = ()


def _is_https_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc)


def validate_equipment_profile(profile: EquipmentProfile) -> list[ValidationIssue]:
    """Return profile errors/warnings without network or hardware calls."""
    issues: list[ValidationIssue] = []
    if not profile.equipment_id.strip():
        issues.append(ValidationIssue("error", "missing_equipment_id", "equipment_id is required"))
    if not profile.manufacturer.strip() or not profile.model.strip():
        issues.append(ValidationIssue("error", "missing_identity", "manufacturer and exact model are required"))
    if profile.verification_status == VerificationStatus.VERIFIED:
        if not profile.source_urls:
            issues.append(ValidationIssue("error", "verified_without_sources", "Verified profiles require source URLs"))
        if not profile.manual_revision:
            issues.append(ValidationIssue("error", "verified_without_manual_revision", "Verified profiles require a manual/document revision"))
    for url in profile.source_urls:
        if not _is_https_url(url):
            issues.append(ValidationIssue("error", "invalid_source_url", f"Source URL must use HTTPS: {url}"))

    port_ids: set[str] = set()
    for port in profile.ports:
        if not port.port_id.strip():
            issues.append(ValidationIssue("error", "missing_port_id", "Every port requires a stable port_id"))
        if port.port_id in port_ids:
            issues.append(ValidationIssue("error", "duplicate_port_id", f"Duplicate port_id: {port.port_id}"))
        port_ids.add(port.port_id)
        if port.channels < 1:
            issues.append(ValidationIssue("error", "invalid_port_channels", f"{port.port_id} must have at least one channel"))
        if any(rate <= 0 for rate in port.sample_rates_hz):
            issues.append(ValidationIssue("error", "invalid_sample_rate", f"{port.port_id} has a non-positive sample rate"))
        if any(depth <= 0 for depth in port.bit_depths):
            issues.append(ValidationIssue("error", "invalid_bit_depth", f"{port.port_id} has a non-positive bit depth"))
        if not port.transport.strip() or not port.connector.strip():
            issues.append(ValidationIssue("error", "incomplete_port_format", f"{port.port_id} requires transport and connector"))

    for band in profile.eq_bands:
        if not band.band_id.strip() or not band.filter_types:
            issues.append(ValidationIssue("error", "incomplete_eq_band", "EQ bands require an ID and at least one filter type"))
        if band.min_frequency_hz <= 0 or band.max_frequency_hz < band.min_frequency_hz:
            issues.append(ValidationIssue("error", "invalid_eq_frequency_range", f"{band.band_id} has an invalid frequency range"))
        if band.max_gain_db < band.min_gain_db:
            issues.append(ValidationIssue("error", "invalid_eq_gain_range", f"{band.band_id} has an invalid gain range"))
        if band.min_q is not None and band.min_q <= 0:
            issues.append(ValidationIssue("error", "invalid_eq_q_range", f"{band.band_id} min_q must be positive"))
        if band.max_q is not None and band.max_q <= 0:
            issues.append(ValidationIssue("error", "invalid_eq_q_range", f"{band.band_id} max_q must be positive"))
        if band.min_q is not None and band.max_q is not None and band.max_q < band.min_q:
            issues.append(ValidationIssue("error", "invalid_eq_q_range", f"{band.band_id} has an inverted Q range"))

    for control in profile.control_interfaces:
        if not _is_https_url(control.documentation_url):
            issues.append(ValidationIssue("error", "control_interface_without_docs", f"{control.protocol} requires an HTTPS documentation URL"))
        if control.supports_write and not control.write_requires_operator_approval:
            issues.append(ValidationIssue("error", "unsafe_write_interface", f"{control.protocol} must require operator approval for writes"))
    return issues


def _find_cycles(adjacency: dict[str, set[str]]) -> list[list[str]]:
    """Find directed device-level cycles. Cycles are warnings, not automatic failures."""
    visiting: list[str] = []
    visited: set[str] = set()
    found: set[tuple[str, ...]] = set()

    def visit(node: str) -> None:
        if node in visiting:
            body = visiting[visiting.index(node):]
            rotations = [tuple(body[i:] + body[:i]) for i in range(len(body))]
            canonical = min(rotations)
            found.add(canonical + (canonical[0],))
            return
        if node in visited:
            return
        visiting.append(node)
        for neighbor in sorted(adjacency.get(node, ())):
            visit(neighbor)
        visiting.pop()
        visited.add(node)

    for node in sorted(adjacency):
        visit(node)
    return [list(cycle) for cycle in sorted(found)]


def validate_signal_flow(graph: SignalFlowGraph) -> list[ValidationIssue]:
    """Validate declared connections; never connects to or controls physical devices."""
    issues: list[ValidationIssue] = []
    devices: dict[str, EquipmentProfile] = {}
    for profile in graph.devices:
        if profile.equipment_id in devices:
            issues.append(ValidationIssue("error", "duplicate_equipment_id", f"Duplicate equipment_id: {profile.equipment_id}"))
            continue
        devices[profile.equipment_id] = profile
        issues.extend(validate_equipment_profile(profile))

    adjacency: dict[str, set[str]] = {device_id: set() for device_id in devices}
    for index, connection in enumerate(graph.connections):
        source = devices.get(connection.source_device_id)
        destination = devices.get(connection.destination_device_id)
        if source is None or destination is None:
            missing = connection.source_device_id if source is None else connection.destination_device_id
            issues.append(ValidationIssue("error", "unknown_device", f"Connection references unknown device: {missing}", index))
            continue

        source_port = next((p for p in source.ports if p.port_id == connection.source_port_id), None)
        destination_port = next((p for p in destination.ports if p.port_id == connection.destination_port_id), None)
        if source_port is None or destination_port is None:
            missing = connection.source_port_id if source_port is None else connection.destination_port_id
            issues.append(ValidationIssue("error", "unknown_port", f"Connection references unknown port: {missing}", index))
            continue

        if source_port.direction != PortDirection.OUTPUT:
            issues.append(ValidationIssue("error", "source_not_output", f"{source.equipment_id}.{source_port.port_id} is not an output", index))
        if destination_port.direction != PortDirection.INPUT:
            issues.append(ValidationIssue("error", "destination_not_input", f"{destination.equipment_id}.{destination_port.port_id} is not an input", index))
        if connection.channel_count < 1:
            issues.append(ValidationIssue("error", "invalid_connection_channels", "Connection channel_count must be positive", index))
        elif connection.channel_count > min(source_port.channels, destination_port.channels):
            issues.append(ValidationIssue("error", "channel_capacity_exceeded", "Connection exceeds the channel capacity of an endpoint", index))

        if source_port.transport != destination_port.transport:
            issues.append(ValidationIssue("error", "transport_mismatch", f"{source_port.transport} cannot directly connect to {destination_port.transport}; model any converter as a separate device", index))

        if connection.sample_rate_hz is not None:
            if connection.sample_rate_hz <= 0:
                issues.append(ValidationIssue("error", "invalid_connection_sample_rate", "Connection sample rate must be positive", index))
            for port in (source_port, destination_port):
                if port.sample_rates_hz and connection.sample_rate_hz not in port.sample_rates_hz:
                    issues.append(ValidationIssue("error", "unsupported_sample_rate", f"{port.port_id} does not support {connection.sample_rate_hz} Hz", index))
        elif source_port.sample_rates_hz and destination_port.sample_rates_hz:
            if not set(source_port.sample_rates_hz).intersection(destination_port.sample_rates_hz):
                issues.append(ValidationIssue("error", "no_common_sample_rate", "Endpoints have no documented common sample rate", index))

        if (
            source_port.direction == PortDirection.OUTPUT
            and destination_port.direction == PortDirection.INPUT
            and source_port.transport == destination_port.transport
            and connection.channel_count > 0
            and connection.channel_count <= min(source_port.channels, destination_port.channels)
        ):
            adjacency[connection.source_device_id].add(connection.destination_device_id)

    for cycle in _find_cycles(adjacency):
        issues.append(ValidationIssue("warning", "signal_flow_cycle", "Signal-flow cycle requires engineer review: " + " -> ".join(cycle)))
    return issues
