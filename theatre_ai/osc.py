"""Minimal OSC 1.0 encoder/decoder with validation.

Used as the only path from model output to protocol bytes.
"""
import struct
import math

_ADDR_FORBIDDEN = set("#*,?[]{}")
MAX_FRAME_BYTES = 2_048
MAX_ARGUMENTS = 32


def _valid_address(address: str) -> bool:
    if not isinstance(address, str) or not address.startswith("/"):
        return False
    if address != "/" and address.endswith("/"):
        return False
    if "//" in address:
        return False
    return all(char not in _ADDR_FORBIDDEN and not char.isspace() and ord(char) >= 32 and ord(char) != 127 for char in address)


def _pad(value: bytes) -> bytes:
    return value + b"\x00" * (4 - len(value) % 4)


def encode(address: str, *args) -> bytes:
    if not _valid_address(address):
        raise ValueError("invalid OSC address")
    if len(args) > MAX_ARGUMENTS:
        raise ValueError("too many OSC arguments")
    tags, payload = ",", b""
    for arg in args:
        if isinstance(arg, bool):
            tags += "T" if arg else "F"
        elif isinstance(arg, int):
            if not -2**31 <= arg < 2**31:
                raise ValueError("int32 overflow")
            tags += "i"
            payload += struct.pack(">i", arg)
        elif isinstance(arg, float):
            if not math.isfinite(arg):
                raise ValueError("non-finite OSC float")
            tags += "f"
            try:
                payload += struct.pack(">f", arg)
            except OverflowError as exc:
                raise ValueError("OSC float32 overflow") from exc
        elif isinstance(arg, str):
            if "\x00" in arg:
                raise ValueError("OSC string contains an embedded NUL")
            encoded = arg.encode("utf-8")
            if len(encoded) > MAX_FRAME_BYTES:
                raise ValueError("OSC string is too long")
            tags += "s"
            payload += _pad(encoded)
        else:
            raise TypeError(f"unsupported OSC arg {type(arg)}")
    frame = _pad(address.encode("utf-8")) + _pad(tags.encode("ascii")) + payload
    if len(frame) > MAX_FRAME_BYTES:
        raise ValueError("OSC frame is too large")
    return frame


def decode(data: bytes):
    if not isinstance(data, bytes) or not 4 <= len(data) <= MAX_FRAME_BYTES or len(data) % 4:
        raise ValueError("invalid OSC frame size")

    def read_string(index: int):
        if index >= len(data):
            raise ValueError("truncated OSC string")
        try:
            end = data.index(b"\x00", index)
        except ValueError as exc:
            raise ValueError("unterminated OSC string") from exc
        next_index = (end // 4 + 1) * 4
        if next_index > len(data):
            raise ValueError("truncated OSC padding")
        if any(data[end:next_index]):
            raise ValueError("nonzero OSC string padding")
        return data[index:end].decode("utf-8"), next_index

    address, index = read_string(0)
    tags, index = read_string(index)
    if not _valid_address(address) or not tags.startswith(","):
        raise ValueError("invalid OSC address or type tag")
    if len(tags) - 1 > MAX_ARGUMENTS:
        raise ValueError("too many OSC arguments")

    output = []
    for tag in tags[1:]:
        if tag == "i":
            if index + 4 > len(data):
                raise ValueError("truncated OSC int32")
            output.append(struct.unpack(">i", data[index:index + 4])[0])
            index += 4
        elif tag == "f":
            if index + 4 > len(data):
                raise ValueError("truncated OSC float32")
            number = struct.unpack(">f", data[index:index + 4])[0]
            if not math.isfinite(number):
                raise ValueError("non-finite OSC float")
            output.append(number)
            index += 4
        elif tag == "s":
            value, index = read_string(index)
            output.append(value)
        elif tag in "TF":
            output.append(tag == "T")
        else:
            raise ValueError(f"unsupported OSC type tag: {tag}")
    if index != len(data):
        raise ValueError("unexpected trailing OSC bytes")
    return address, output


def validate_against(address: str, args: list, spec: dict):
    """Validate an OSC message against a console's verified protocol dictionary."""
    if address not in spec:
        raise ValueError(f"address not in verified dictionary: {address}")
    rules = spec[address]
    if len(args) != len(rules):
        raise ValueError(f"{address}: expected {len(rules)} args, got {len(args)}")
    for value, (expected_type, low, high) in zip(args, rules):
        if not isinstance(value, expected_type):
            raise TypeError(f"{address}: argument is not {expected_type.__name__}")
        if low is not None and not (low <= value <= high):
            raise ValueError(f"{address}: value outside [{low},{high}]")
