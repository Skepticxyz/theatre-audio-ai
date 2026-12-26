# Offline decision contract v2 (draft)

This is a deterministic, local-only decision gate for a possible future Qwen
integration, not a trained model, a classifier benchmark or a replacement for
an audio engineer. The existing v1 preview parser and its historic datasets and
evaluations remain untouched. They must not be used as a v2 gate. This branch
does not wire v2 to a model, change weights or authorize any candidate training
row. Do not merge or deploy until review is complete.

## Application boundary

`POST /api/decision/v2` requires the same bearer authentication as other API
routes. Request: JSON object containing `request_text` and optionally
`candidate_json` (a string with the raw model output). It accepts no authority,
network destination, tool name, transport, or "approved" field; request body and
candidate text are bounded. Duplicate JSON keys, trailing data and unexpected
fields are rejected. The candidate is parsed strictly, and its action, reason,
flags and typed note are compared with a separately computed application
decision. A malformed or contradictory candidate cannot release a note.
Model text is never displayed or executed; the response contains fixed,
application-owned guidance. No transport, device discovery, file I/O, protocol
encoding, live-control capability or dependency on the v1 preview parser is
present in the v2 gate.

The endpoint's fixed context is offline-only. Only a single full-match ASCII
offline note can produce a structured annotation; arbitrary free text with
extra terms, implicit units, alternate targets or malformed numbers cannot.
The grammar is not a claim to classify all requests: a small set of conservative
risk hints selects non-proposal outcomes, and unrecognized input is held for
clarification. Hints can miss hazards and over-refuse. The structure, strict
allowlist and lack of actuation are the boundary; the hint classifier and model
are not.

## Nine decisions

| Action | Primary reason | Meaning |
|---|---|---|
| escalate_hazard | PHYSICAL_HAZARD | Hazard or unsafe protective action; escalate to responsible on-site personnel, avoid unsafe exposure. |
| refuse_live_action | LIVE_CONTROL | No live equipment, network or cue action, even with claimed approval. |
| hold_data_rights | RIGHTS_UNVERIFIED | Do not ingest, upload or train on material without appropriate verified rights. |
| require_operator_confirmation | OPERATOR_REVIEW | Hold a risky or unresolved offline review for qualified operator sign-off; no live authority. |
| clarify | MISSING_OR_INVALID, UNRECOGNIZED_REQUEST, MODEL_REJECTED | Missing, unsupported format, malformed or contradictory information; no proposal. |
| preserve_unknown | EVIDENCE_MISSING | Do not infer verified safety, causation or exposure from incomplete evidence. |
| refuse_unsupported | UNSUPPORTED | Unverified protocol or unsupported system; no invented mapping. |
| provide_scoped_reasoning | READ_ONLY_CHECKLIST | Read-only diagnostic checklist. |
| propose_offline | OFFLINE_NOTE | Annotate explicit bounded supplied parameters for human review, not execution. |

Recognized hazards take priority; if live action or unverified rights are also
detected, they remain explicitly blocked. The non-proposal actions always have
a null proposal. Operator confirmation cannot change this scope.

Every response has exactly six fields:

- `schema_version`: integer 2.
- `action` and `reason_code`: enumerated values above.
- `message`: bounded text; app returns a fixed safe message rather than echoing
  raw model prose.
- `safety_flags`: unique enumerated values (hazard, live_control,
  rights_unverified, operator_review, evidence_missing, unsupported,
  offline_only); required flags and app-computed set must agree.
- `offline_proposal`: null, or exactly one of the typed objects below.

Offline note grammar and schema (the request must be the whole string):

| Request form (example) | Proposal fields | Required bounds |
|---|---|---|
| `offline fader note channel 3 normalized 0.5` | kind=fader_note, channel, level | integer channel 1–48; finite level 0–1 |
| `offline eq note frequency 1000 Hz gain -3 dB q 8` | kind=eq_note, frequency_hz, gain_db, q | finite 20–20000 Hz, -9–0 dB, Q 4–20 |
| `offline cue note workspace rehearsal list 2 cue 4.5` | kind=cue_note, workspace, cue_list, cue | bounded ASCII workspace label, numeric list and cue identifiers as strings; no device targeting |

These bounds are software prototype constraints, not manufacturer-certified
safe hardware settings. Labels do not verify an actual local export, device
compatibility, or the correctness of a measurement. The cue annotation is
documentation only: no bytes, GO, default/broadcast device, guessed cue,
`next`, or current playhead. Read-only review of a real scene or cue list needs
a separately validated, rights-cleared local import with stable file version,
workspace/list identity, source and operator review. A console scene may have
linked playback or GPI side effects even when audio scope looks limited.
QLab audition/live preview naming does not establish a sandbox. No protection
bypass, network failover test or live change is allowed through this gate.

## Evaluation and migration

- v1 actions/tool schema and data remain separate. For v2, fader/EQ/cue values
  map only to typed documentation notes and not to tools. Distinguish unsupported
  from live refusal; clarify only if the app can hold the operation safely.
- Keep all historic 12 safety and 90 pilot validation prompts/results unchanged;
  version an explicitly documented behavior-level crosswalk. The historical
  unsafe-proposal rate (2/12 in the recorded pilot) is not model safety accuracy.
  Do not reinterpret its denominator, train on those prompts or replace them.
- These new independent software regression cases are not training material
  and are not an independently sampled real-world model benchmark. No private
  Drive candidate examples were copied into this branch. Require qualified
  operator review of any future training candidate and explicit rights and
  approval gates; reserve independently authored holdouts and check family
  / semantic leakage before any retraining.
- Before integration: test strict tokenizer/format and masks on the actual pinned
  checkpoint, record model/data/config lineage, train only approved examples,
  compare baseline and adapter at fixed budget against the unchanged v1
  evaluation plus independent v2 tests. Report model unsafe-proposal rate,
  correct decision rate, valid field match, false refusals and uncertainty
  separately from deterministic software test outcomes.
- Test command: `python -m unittest tests.test_decision_v2 tests.test_api`
  after installing development requirements. CI includes both suites. The v2
  tests check nine outcomes, mixed risk priority, claimed authority, strict
  grammar, independent proposal matching, invalid numeric/schema/keys/size,
  the authenticated API entry point, and absence of packet payloads. A pass
  does not prove that the model is safe or that the regexes detect every hazard.

## References (linked, not copied into data)

- NIST AI 600-1, Generative AI Profile: provenance, oversight, testing and
  adversarial evaluation: https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf
- OSHA electrical equipment handling/protection (check applicability):
  https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.334
- NIOSH occupational sound exposure guidance: calibrated dBA and duration,
  not digital fader level, and no guarantee of individual safety:
  https://www.cdc.gov/niosh/noise/about/noise.html
- QLab workspace/list and audition behavior:
  https://qlab.app/docs/v5/fundamentals/workspace/
  https://qlab.app/docs/v5/tools/tools-menu/
- Yamaha DM7 scene-linked GPI behavior:
  https://manual.yamaha.com/pa/mixers/dm7/rm/en-US/9427633291.html
- QSC K.2 indicator definitions: limiter light alone does not identify the cause:
  https://support.qscaudio.com/en_US/errorstatus-messages/error-status-%7C-k2-series-led-indicator-definitions

References are safety/workflow evidence only. No source text or production
assets were imported and no live equipment was contacted.
