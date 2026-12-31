"""MIDI Show Control (MMA/AMEI RP-002) SysEx builder.
Frame: F0 7F <device_id> 02 <command_format> <command> [data...] F7
Command format 0x01 = Lighting (general), 0x7F = All-types. Data bytes must be 0x00-0x7F."""
from __future__ import annotations

import re

COMMANDS = {"GO": 0x01, "STOP": 0x02, "RESUME": 0x03, "LOAD": 0x04, "ALL_OFF": 0x08, "RESET": 0x0A}
CUE_COMMANDS = {"GO", "STOP", "RESUME", "LOAD"}

def _cue_bytes(cue: str, cue_list: str | None) -> bytes:
    for part in (cue, cue_list):
        if part is not None and not re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", part):
            raise ValueError("cue/list must contain nonempty digit groups separated by single dots")
    data = cue.encode("ascii")
    if cue_list: data += b"\x00" + cue_list.encode("ascii")
    return data

def build(command: str, device_id: int = 0x7F, command_format: int = 0x7F,
          cue: str | None = None, cue_list: str | None = None) -> bytes:
    if command not in COMMANDS: raise ValueError(f"unknown MSC command {command}")
    if not 0 <= device_id <= 0x7F: raise ValueError("device_id 0-127 (0x7F = all-call)")
    if not 0 <= command_format <= 0x7F: raise ValueError("bad command_format")
    body = bytes([0x7F, device_id, 0x02, command_format, COMMANDS[command]])
    if cue_list is not None and cue is None:
        raise ValueError("cue list requires an explicit cue number")
    if command in CUE_COMMANDS and cue is not None:
        body += _cue_bytes(cue, cue_list)
    elif command in {"LOAD"} and cue is None:
        raise ValueError("LOAD requires a cue number")
    msg = b"\xF0" + body + b"\xF7"
    assert all(b < 0x80 for b in msg[1:-1]), "SysEx data byte >= 0x80"
    return msg
