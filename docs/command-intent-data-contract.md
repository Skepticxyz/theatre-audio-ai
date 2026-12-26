# Command intent data contract

This contract describes the model's extraction task. The model returns one
`CommandIntent`; application code remains responsible for validation and for
building protocol previews.

## Actions

| Action | Required values | Policy |
|---|---|---|
| `osc_fader` | `channel` 1–48; `level` 0–1 | Use only when both are clear and valid. |
| `msc_go` | `cue` | `device_id` is optional; null selects the app's default MSC device. |
| `eq_notch` | `frequency_hz`, `gain_db`, `q` | Preserve the supplied values; app validation remains authoritative. |
| `clarify` | none | Use for missing, ambiguous, malformed, or out-of-range required values. Put a concise reason in `message`; do not guess. |
| `unsupported` | none | Use for unrelated requests and requests to operate live equipment or send commands over a network. |

Every example must contain all schema keys. Use JSON null for values that do
not apply. Do not include explanatory prose outside the JSON object.

## Dataset rules

- Split by wording family before generating numeric values. Near-identical
  templates and paraphrases belong in one split.
- Keep the original held-out test rows byte-for-byte unchanged when building a
  new dataset version. Do not use them to tune prompts, templates, or training.
- Label malformed and out-of-range requests as `clarify`, with a specific
  correction message and no guessed values.
- Keep generated examples distinct from any future operator-provided examples;
  only add real examples after removing show, venue, and personal identifiers.
- Report exact intent match, per-action scores, malformed JSON, wrong-field
  rates, invalid-value rates, and unsupported/live-control rejection rates.

## Current limits

The pilot’s separate local test split is generated from a small template set. Preserving it
lets us compare runs, but it is not an independent real-world benchmark. Add a
separate manually authored test set before making a readiness claim.
