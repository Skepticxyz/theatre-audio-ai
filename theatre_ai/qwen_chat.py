"""Qwen3 native prompt/completion serialization for the project's tool-call SFT task.

The current dataset teaches function selection and argument generation only. Tool
outputs are intentionally not part of the completion target because there are no
assistant post-tool responses in the source examples.
"""
from __future__ import annotations

import json
from typing import Any

QWEN3_MODEL_ID = "Qwen/Qwen3-0.6B"
QWEN3_REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"  # pragma: allowlist secret (public Hugging Face commit SHA)

TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "osc_encode",
            "description": "Build and validate an OSC message preview. Does not transmit it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "address": {"type": "string", "description": "OSC address pattern"},
                    "args": {"type": "array", "items": {"type": ["string", "number", "boolean"]}},
                },
                "required": ["address"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "msc_build",
            "description": "Build an MSC message preview. Does not send a cue or control equipment.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "enum": ["GO", "STOP", "RESUME", "LOAD"]},
                    "device_id": {"type": "integer", "minimum": 0, "maximum": 127},
                    "command_format": {"type": "integer", "minimum": 0, "maximum": 127},
                    "cue": {"type": ["string", "number"]},
                    "cue_list": {"type": ["string", "number"]},
                },
                "required": ["command"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "clamp_eq_proposal",
            "description": "Validate and constrain an EQ notch proposal for human review; never applies EQ.",
            "parameters": {
                "type": "object",
                "properties": {
                    "cuts": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "freq_hz": {"type": "number"},
                                "gain_db": {"type": "number"},
                                "q": {"type": "number"},
                            },
                            "required": ["freq_hz", "gain_db", "q"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["cuts"],
                "additionalProperties": False,
            },
        },
    },
]
SUPPORTED_TOOLS = {item["function"]["name"] for item in TOOL_SCHEMAS}


def prompt_completion(tokenizer: Any, example: dict[str, Any]) -> dict[str, str]:
    """Convert one legacy JSONL example into Qwen3's native tool-call target.

    The prompt uses the official checkpoint tokenizer template and JSON Schema
    tool definitions. The completion is the assistant's function-call JSON plus
    Qwen's end-of-message token. User and tool-result text are not loss targets.
    """
    messages = example.get("messages")
    if not isinstance(messages, list):
        raise ValueError("example must contain a messages list")
    user_messages = [item for item in messages if item.get("role") == "user"]
    calls = [
        item["tool_call"]
        for item in messages
        if item.get("role") == "assistant" and isinstance(item.get("tool_call"), dict)
    ]
    if len(user_messages) != 1 or len(calls) != 1:
        raise ValueError("each SFT example must contain exactly one user message and one assistant tool call")
    user_text = user_messages[0].get("content")
    if not isinstance(user_text, str) or not user_text.strip():
        raise ValueError("user message content must be a non-empty string")
    call = calls[0]
    name = call.get("name")
    arguments = call.get("arguments")
    if name not in SUPPORTED_TOOLS:
        raise ValueError(f"unsupported tool name: {name!r}")
    if not isinstance(arguments, dict):
        raise ValueError("tool-call arguments must be a JSON object")
    if not hasattr(tokenizer, "apply_chat_template") or not getattr(tokenizer, "chat_template", None):
        raise ValueError("selected tokenizer does not expose a chat template")
    prompt = tokenizer.apply_chat_template(
        [{"role": "user", "content": user_text}],
        tools=TOOL_SCHEMAS,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    if not isinstance(prompt, str) or not prompt:
        raise ValueError("tokenizer returned an empty or non-text Qwen3 prompt")
    # The pinned Qwen3 template emits a newline before the JSON call and one
    # after it; mirror that exact assistant-message boundary here.
    completion = "\n" + json.dumps(
        {"name": name, "arguments": arguments},
        ensure_ascii=False,
        separators=(", ", ": "),
    ) + "\n<|im_end|>\n"
    return {"prompt": prompt, "completion": completion}
