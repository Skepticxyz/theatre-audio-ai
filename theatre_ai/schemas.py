"""Typed, validated records for retrieval-grounded facts (pinouts etc.).
Stdlib only. Every record carries provenance; unverified records are excluded from gold eval sets."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
import json

@dataclass
class Pin:
    pin: int
    signal: str

@dataclass
class ConnectorRecord:
    connector: str
    device: str
    pins: list[Pin]
    source_doc: str
    verified_by: str | None = None   # human reviewer; None => never used as gold

    def __post_init__(self):
        self.pins = [p if isinstance(p, Pin) else Pin(**p) for p in self.pins]
        nums = [p.pin for p in self.pins]
        if len(nums) != len(set(nums)):
            raise ValueError(f"{self.connector}: duplicate pin numbers")
        if any(n < 1 for n in nums):
            raise ValueError(f"{self.connector}: pin numbers start at 1")
        if not self.source_doc:
            raise ValueError("source_doc (provenance) required")

    def pin_signal(self, n: int) -> str | None:
        return next((p.signal for p in self.pins if p.pin == n), None)

def load_records(path: str) -> list[ConnectorRecord]:
    with open(path) as f:
        return [ConnectorRecord(**r) for r in json.load(f)]

def dump_records(recs: list[ConnectorRecord], path: str):
    with open(path, "w") as f:
        json.dump([asdict(r) for r in recs], f, indent=2)
