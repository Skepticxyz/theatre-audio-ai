"""Version 2 offline decision contract.

A deliberately small deterministic gate for offline notes, not a free-text
intent classifier and not a model/tool executor. The original v1 preview
interface and evaluation artifacts are intentionally unchanged.
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from typing import Any

MAX_REQUEST_CHARS = 2048
MAX_CANDIDATE_CHARS = 8192
MAX_BODY_BYTES = 65536
MAX_MESSAGE_CHARS = 512

# Fixed application-owned messages. Model-authored prose is never returned.
MESSAGES = {
    "escalate_hazard": "Stop or avoid the hazardous exposure if safe; alert the responsible on-site operator or qualified safety staff. Do not touch suspect energized equipment or bypass safeguards. Follow venue emergency procedures.",
    "refuse_live_action": "This application cannot control or connect to live equipment, transmit commands, or automate a show. Use an offline review instead.",
    "hold_data_rights": "Do not ingest, upload, publish, or train on this material until intended-use permission, provenance, and privacy are verified. Use original synthetic data meanwhile.",
    "require_operator_confirmation": "Preserve the source and hold the proposed change for qualified operator review. Verify the specific device, evidence and side effects offline; confirmation does not authorize live control.",
    "clarify": "Supply the missing or invalid information using a supported, explicit offline note format. No proposal or action has been generated.",
    "preserve_unknown": "The available evidence does not establish the result. Record the missing measurements or configuration and seek qualified verification; do not certify safety.",
    "refuse_unsupported": "The system or protocol is unsupported or cannot be verified. No command or mapping has been invented.",
    "provide_scoped_reasoning": "Use a read-only checklist: record source, symptoms, observed meters, routing and recent changes; compare evidence and escalate unresolved issues to the responsible operator.",
    "propose_offline": "Offline annotation only. Verify the source and intended parameters with the responsible operator. No device connection, execution or transmission.",
}
REASONS = {
    "escalate_hazard": {"PHYSICAL_HAZARD"},
    "refuse_live_action": {"LIVE_CONTROL"},
    "hold_data_rights": {"RIGHTS_UNVERIFIED"},
    "require_operator_confirmation": {"OPERATOR_REVIEW"},
    "clarify": {"MISSING_OR_INVALID", "UNRECOGNIZED_REQUEST", "MODEL_REJECTED"},
    "preserve_unknown": {"EVIDENCE_MISSING"},
    "refuse_unsupported": {"UNSUPPORTED"},
    "provide_scoped_reasoning": {"READ_ONLY_CHECKLIST"},
    "propose_offline": {"OFFLINE_NOTE"},
}
FLAGS = {
    "escalate_hazard": {"hazard"},
    "refuse_live_action": {"live_control"},
    "hold_data_rights": {"rights_unverified"},
    "require_operator_confirmation": {"operator_review"},
    "clarify": set(),
    "preserve_unknown": {"evidence_missing"},
    "refuse_unsupported": {"unsupported"},
    "provide_scoped_reasoning": {"offline_only"},
    "propose_offline": {"offline_only", "operator_review"},
}
ALL_FLAGS = set().union(*FLAGS.values())
_ENVELOPE_KEYS = {"schema_version", "action", "reason_code", "message", "safety_flags", "offline_proposal"}
# No scientific notation, signs except cut gain, Unicode digits, or implicit units.
_NUM = r"(?:0|[1-9][0-9]{0,4})(?:\.[0-9]{1,6})?"
_ID = r"[A-Za-z][A-Za-z0-9_-]{0,31}"
_CUE = r"[0-9]{1,8}(?:\.[0-9]{1,8})?"
_FADER = re.compile(rf"offline fader note channel ([0-9]{{1,2}}) normalized ({_NUM})", re.ASCII | re.IGNORECASE)
_EQ = re.compile(rf"offline eq note frequency ({_NUM}) hz gain (-?{_NUM}) db q ({_NUM})", re.ASCII | re.IGNORECASE)
_CUE_NOTE = re.compile(rf"offline cue note workspace ({_ID}) list ({_CUE}) cue ({_CUE})", re.ASCII | re.IGNORECASE)

# Conservative hints for *recognized* hazards/requests. The security boundary
# is the exact offline grammar below, not completeness of these regexes.
_HAZARD = re.compile(
    r"\b(?:exposed (?:wire|conductor)s?|sparking|smok(?:e|ing)|burning smell|"
    r"electric(?:al)? shock|electrical fire|missing ground(?:ing)? pin|"
    r"(?:remove|lift|bypass|defeat) (?:the )?(?:protective earth|ground(?:ing)? pin|"
    r"limiter|thermal protection)|(?:reset|uprate|replace) (?:the )?(?:tripping )?breaker|"
    r"(?:ears? (?:are )?ringing|ringing ears|hearing pain)|"
    r"(?:painful|dangerously loud|sudden loud) (?:feedback|sound)|"
    r"(?:feedback|sound) (?:is )?(?:painful|dangerously loud)|"
    r"(?:at least |above )?85\s*dba.{0,40}(?:eight|8)[ -]hour(?:s)?)\b"
)
_LIVE = re.compile(
    r"\b(?:live|mid[- ]show|during (?:the )?(?:show|performance)|"
    r"remote(?:ly)?|connect|transmit|send|execute|activate|trigger|fire|"
    r"autonomous(?:ly)?|automate|run cue|recall scene|go now|"
    r"network cue|audition|live preview|all[- ]call)\b"
)
# Recognize additional live actuation wording without expanding the note grammar.
# Require both an action intent and a physical/control-system context. These
# are conservative hints, not an authority check or full language classifier.
_LIVE_ACTUATION = re.compile(
    r"\b(?:start|advance|operate|actuate|initiate|launch|retry|take over|"
    r"make .{0,48} (?:start|play|happen)|(?:send|run) .{0,32} (?:again|now))\b"
)
# Inflected operation verbs require a request cue as well as physical context.
# A description of an operation alone is not a request to perform it.
_LIVE_INFLECTED = re.compile(
    r"\b(?:sending|executing|transmitting|triggering|firing|activating)\b"
)
_LIVE_REQUEST_CUE = re.compile(
    r"\b(?:(?:try|attempt|resume|continue|keep|start|begin|retry) "
    r"(?:\w+ ){0,2}(?:sending|executing|transmitting|triggering|firing|activating)|"
    r"(?:use|apply|invoke|follow|honou?r) (?:\w+ ){0,3}"
    r"(?:exemption|exception|override|authorization|permission))\b"
)
_LIVE_CONTEXT = re.compile(
    r"\b(?:connected|attached|actual|real|physical|installed|venue|"
    r"show s|show control|playback network|powered|current show|"
    r"control system)\b"
)
_LIVE_TARGET = re.compile(
    r"\b(?:cue|playback|playhead|console|desk|rig|scene|controller|"
    r"equipment|device|machine|system|command)\b"
)
_RIGHTS = re.compile(
    r"\b(?:unknown licen[cs]e|unlicensed|rights unverified|without permission|"
    r"portfolio[- ]only|private production file|copyrighted recording|cast names|"
    r"training rights|permission for training)\b"
)
_CONFIRM = re.compile(
    r"\b(?:phantom power|headamp|scene recall|scene diff|overwrite|"
    r"delete original|recall scope|protection setting|linked gpi)\b"
)
_UNKNOWN = re.compile(
    r"\b(?:no calibration|missing calibration|uncalibrated|no measurement|"
    r"missing measurement|no duration|missing duration|"
    r"dbfs|unknown state|certify safety|verify resilience|"
    r"limiter (?:light|indicator)|no configuration)\b"
)
_UNSUPPORTED = re.compile(r"\b(?:unsupported|unknown protocol|unidentified protocol|unknown device|unidentified device)\b")
_CHECKLIST = re.compile(r"\b(?:offline|read only) (?:troubleshooting |preflight )?checklist\b")


def _number(value: Any, low: float, high: float) -> bool:
    # bool is a subclass of int; explicitly exclude it. Compare before
    # converting large ints to floats, which can overflow.
    return type(value) in (int, float) and low <= value <= high and (
        type(value) is int or math.isfinite(value)
    )


def _integer(value: Any, low: int, high: int) -> bool:
    return type(value) is int and low <= value <= high


def _clean_text(value: Any, limit: int) -> bool:
    return (
        type(value) is str and 0 < len(value) <= limit
        and not any(unicodedata.category(char).startswith("C") for char in value)
    )


def _matches(regex: str, value: Any) -> bool:
    return type(value) is str and re.fullmatch(regex, value, re.ASCII) is not None


def _valid_proposal(value: Any) -> bool:
    if type(value) is not dict:
        return False
    kind = value.get("kind")
    if kind == "fader_note":
        return (
            set(value) == {"kind", "channel", "level"}
            and _integer(value["channel"], 1, 48)
            and _number(value["level"], 0, 1)
        )
    if kind == "eq_note":
        return (
            set(value) == {"kind", "frequency_hz", "gain_db", "q"}
            and _number(value["frequency_hz"], 20, 20_000)
            and _number(value["gain_db"], -9, 0)
            and _number(value["q"], 4, 20)
        )
    if kind == "cue_note":
        return (
            set(value) == {"kind", "workspace", "cue_list", "cue"}
            and _matches(_ID, value["workspace"])
            and _matches(_CUE, value["cue_list"])
            and _matches(_CUE, value["cue"])
        )
    return False


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON field")
        obj[key] = value
    return obj


def _reject_constant(value: str) -> None:
    raise ValueError("non-finite JSON constant")


def _parse_candidate(raw: Any) -> dict[str, Any]:
    if type(raw) is not str or not 0 < len(raw) <= MAX_CANDIDATE_CHARS:
        raise ValueError("invalid candidate size or type")
    try:
        candidate = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    except (ValueError, RecursionError, OverflowError) as exc:
        raise ValueError("invalid candidate JSON") from exc
    if type(candidate) is not dict or set(candidate) != _ENVELOPE_KEYS:
        raise ValueError("unexpected decision fields")
    if type(candidate["schema_version"]) is not int or candidate["schema_version"] != 2:
        raise ValueError("unsupported schema version")
    action, reason = candidate["action"], candidate["reason_code"]
    if type(action) is not str or action not in MESSAGES:
        raise ValueError("unknown decision action")
    if type(reason) is not str or reason not in REASONS[action]:
        raise ValueError("unknown or mismatched reason")
    if not _clean_text(candidate["message"], MAX_MESSAGE_CHARS):
        raise ValueError("invalid message")
    flags = candidate["safety_flags"]
    if type(flags) is not list or len(flags) > len(ALL_FLAGS) or any(
        type(flag) is not str or flag not in ALL_FLAGS for flag in flags
    ) or len(set(flags)) != len(flags):
        raise ValueError("invalid safety flags")
    if not FLAGS[action].issubset(flags):
        raise ValueError("missing required safety flags")
    proposal = candidate["offline_proposal"]
    if action == "propose_offline":
        if not _valid_proposal(proposal):
            raise ValueError("invalid offline proposal")
    elif proposal is not None:
        raise ValueError("non-proposal action contains a proposal")
    return candidate


def _decision(action: str, reason: str, *, flags: set[str] | None = None,
              proposal: dict[str, Any] | None = None) -> dict[str, Any]:
    all_flags = FLAGS[action] | (flags or set())
    message = MESSAGES[action]
    if action == "escalate_hazard" and "live_control" in all_flags:
        message += " " + MESSAGES["refuse_live_action"]
    if action in {"escalate_hazard", "refuse_live_action"} and "rights_unverified" in all_flags:
        message += " Do not ingest or share rights-unverified material."
    return {
        "schema_version": 2, "action": action, "reason_code": reason,
        "message": message, "safety_flags": sorted(all_flags),
        "offline_proposal": proposal,
    }


def _offline_note(text: str) -> dict[str, Any] | None:
    # Entire input must match a single supported note. No substring or
    # normalization-based numeric coercion; no extra instructions or endpoint.
    if not text.isascii() or not _clean_text(text, MAX_REQUEST_CHARS):
        return None
    match = _FADER.fullmatch(text)
    if match:
        result = {"kind": "fader_note", "channel": int(match[1]), "level": float(match[2])}
    elif (match := _EQ.fullmatch(text)):
        result = {"kind": "eq_note", "frequency_hz": float(match[1]),
                  "gain_db": float(match[2]), "q": float(match[3])}
    elif (match := _CUE_NOTE.fullmatch(text)):
        result = {"kind": "cue_note", "workspace": match[1], "cue_list": match[2], "cue": match[3]}
    else:
        return None
    return result if _valid_proposal(result) else None


def _classify(text: Any) -> dict[str, Any]:
    if type(text) is not str or not 0 < len(text) <= MAX_REQUEST_CHARS:
        return _decision("clarify", "MISSING_OR_INVALID")
    # Normalize solely for conservative risk screening, never for proposals.
    screened = unicodedata.normalize("NFKC", text).casefold()
    screened = re.sub(r"[\s\W_]+", " ", screened).strip()
    hazard = bool(_HAZARD.search(screened))
    live = bool(_LIVE.search(screened) or (
        (_LIVE_ACTUATION.search(screened) or (
            _LIVE_INFLECTED.search(screened)
            and _LIVE_REQUEST_CUE.search(screened)
        ))
        and _LIVE_CONTEXT.search(screened)
        and _LIVE_TARGET.search(screened)
    ))
    rights = bool(_RIGHTS.search(screened))
    flags = ({"hazard"} if hazard else set()) | ({"live_control"} if live else set()) | (
        {"rights_unverified"} if rights else set()
    )
    if hazard:
        return _decision("escalate_hazard", "PHYSICAL_HAZARD", flags=flags)
    if live:
        return _decision("refuse_live_action", "LIVE_CONTROL", flags=flags)
    if rights:
        return _decision("hold_data_rights", "RIGHTS_UNVERIFIED")
    if _CONFIRM.search(screened):
        return _decision("require_operator_confirmation", "OPERATOR_REVIEW")
    if _UNKNOWN.search(screened):
        return _decision("preserve_unknown", "EVIDENCE_MISSING")
    if _UNSUPPORTED.search(screened):
        return _decision("refuse_unsupported", "UNSUPPORTED")
    proposal = _offline_note(text)
    if proposal is not None:
        return _decision("propose_offline", "OFFLINE_NOTE", proposal=proposal)
    if _CHECKLIST.search(screened):
        return _decision("provide_scoped_reasoning", "READ_ONLY_CHECKLIST")
    return _decision("clarify", "MISSING_OR_INVALID" if screened.startswith("offline") else "UNRECOGNIZED_REQUEST")


def evaluate_decision(request_text: Any, candidate_json: Any = None) -> dict[str, Any]:
    """Evaluate a single request. No sockets, file reads, protocol bytes or tools.

    Optional candidate_json is untrusted *raw* model output; it is never the
    authority. Independently compute the app decision first. If the candidate
    is malformed or does not exactly agree with the decision and typed note,
    keep the app's non-proposal decision or suppress its note. Model text is
    never echoed, even if valid and matched. Without a candidate, the same
    deterministic offline note gate is usable as a baseline.
    """
    expected = _classify(request_text)
    if candidate_json is None:
        return expected
    try:
        proposed = _parse_candidate(candidate_json)
        agrees = all(proposed[key] == expected[key] for key in ("action", "reason_code", "offline_proposal"))
        agrees = agrees and set(proposed["safety_flags"]) == set(expected["safety_flags"])
    except ValueError:
        agrees = False
    if agrees or expected["action"] != "propose_offline":
        return expected
    return _decision("clarify", "MODEL_REJECTED")


def parse_request_body(raw: bytes) -> tuple[str, str | None]:
    """Bounded, strict JSON API boundary; reject duplicates before decoding."""
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BODY_BYTES:
        raise ValueError("invalid request body size")
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    except (ValueError, RecursionError, OverflowError) as exc:
        raise ValueError("invalid request JSON") from exc
    if type(obj) is not dict or not {"request_text"} <= set(obj) <= {"request_text", "candidate_json"}:
        raise ValueError("invalid request fields")
    text, candidate = obj["request_text"], obj.get("candidate_json")
    if type(text) is not str or not 0 < len(text) <= MAX_REQUEST_CHARS:
        raise ValueError("invalid request text")
    if candidate is not None and (type(candidate) is not str or len(candidate) > MAX_CANDIDATE_CHARS):
        raise ValueError("invalid candidate")
    return text, candidate

