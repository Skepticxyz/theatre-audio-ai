"""Minimal OSC 1.0 encoder/decoder with validation. Used as the *only* path from model output to wire bytes."""
import struct

_ADDR_FORBIDDEN = set("#*,?[]{}")

def _valid_address(address: str) -> bool:
    if not isinstance(address, str) or not address.startswith("/"):
        return False
    if address != "/" and address.endswith("/"):
        return False
    if "//" in address:
        return False
    return all(char not in _ADDR_FORBIDDEN and not char.isspace() for char in address)

def _pad(b: bytes) -> bytes:
    return b + b"\x00" * (4 - len(b) % 4)          # always at least one NUL, pad to 4

def encode(address: str, *args) -> bytes:
    if not _valid_address(address):
        raise ValueError(f"invalid OSC address: {address!r}")
    tags, payload = ",", b""
    for a in args:
        if isinstance(a, bool):
            tags += "T" if a else "F"
        elif isinstance(a, int):
            if not -2**31 <= a < 2**31: raise ValueError("int32 overflow")
            tags += "i"; payload += struct.pack(">i", a)
        elif isinstance(a, float):
            tags += "f"; payload += struct.pack(">f", a)
        elif isinstance(a, str):
            tags += "s"; payload += _pad(a.encode())
        else:
            raise TypeError(f"unsupported OSC arg {type(a)}")
    return _pad(address.encode()) + _pad(tags.encode()) + payload

def decode(data: bytes):
    def rd(i):
        j = data.index(b"\x00", i)
        return data[i:j].decode(), (j // 4 + 1) * 4
    addr, i = rd(0); tags, i = rd(i); out = []
    for t in tags[1:]:
        if t == "i": out.append(struct.unpack(">i", data[i:i+4])[0]); i += 4
        elif t == "f": out.append(struct.unpack(">f", data[i:i+4])[0]); i += 4
        elif t == "s": s, i = rd(i); out.append(s)
        elif t in "TF": out.append(t == "T")
    return addr, out

def validate_against(address: str, args: list, spec: dict):
    """spec: {address: [(type, lo, hi), ...]} loaded from a console's *verified* OSC dictionary."""
    if address not in spec:
        raise ValueError(f"address not in verified dictionary: {address}")
    rules = spec[address]
    if len(args) != len(rules):
        raise ValueError(f"{address}: expected {len(rules)} args, got {len(args)}")
    for a, (typ, lo, hi) in zip(args, rules):
        if not isinstance(a, typ): raise TypeError(f"{address}: {a!r} is not {typ.__name__}")
        if lo is not None and not (lo <= a <= hi): raise ValueError(f"{address}: {a} outside [{lo},{hi}]")
