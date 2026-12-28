"""Frozen validation rules and prompt used by the historical Acer evaluation."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CommandIntent(BaseModel):
    """Small, validated action envelope returned by the local model."""

    model_config = ConfigDict(extra="forbid")

    action: Literal["osc_fader", "msc_go", "eq_notch", "unsupported", "clarify"]
    channel: int | None = Field(default=None, ge=1, le=48)
    level: float | None = Field(default=None, ge=0.0, le=1.0)
    cue: str | None = None
    device_id: int | None = Field(default=None, ge=0, le=127)
    frequency_hz: float | None = Field(default=None, gt=0.0)
    gain_db: float | None = Field(default=None, ge=-9.0, le=0.0)
    q: float | None = Field(default=None, ge=4.0, le=20.0)
    message: str | None = Field(default=None, max_length=240)


SYSTEM_PROMPT = (
    "Convert one theatre-audio operator request into exactly one supported action. "
    "Supported actions: osc_fader (channel 1-48, normalized level 0-1), "
    "msc_go (cue and optional device_id 0-127), eq_notch (frequency_hz, gain_db -9 to 0, q 4 to 20). "
    "Use clarify when required arguments are missing or ambiguous. Use unsupported for anything else. "
    "Never guess missing values. Return every schema field; use null when not applicable."
)
