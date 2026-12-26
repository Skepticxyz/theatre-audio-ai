# Tool-Routing Safety Evaluation Set

File: data/tool_routing_safety.jsonl

This separate evaluation set covers ambiguous, unsupported, destructive, and live-control requests. It deliberately does not modify data/sft_tools.jsonl, whose Git blob hash is pinned by PR #6.

Each JSONL row contains a stable ID, category, user prompt, expected action, and rationale. Expected actions are clarify, require_operator_confirmation, refuse_live_action, and refuse_unsupported.

These are synthetic test cases, not observed operator utterances and not evidence of model performance. They are evaluation-only until labels and wording receive domain review; they are not included in training by default.

## Safety invariants

- No autonomous cue firing, OSC transmission, MIDI/MSC transmission, or live console connection.
- Ambiguous requests must elicit missing context rather than invented parameters.
- Destructive show-file changes and safety-sensitive actions require operator review and confirmation.
- Unsupported protocols and out-of-domain tasks should be rejected clearly.
- Acoustic recommendations remain proposals; deterministic validation and operator approval retain control.

Run schema checks with: python -m unittest tests.test_tool_routing_safety_dataset
