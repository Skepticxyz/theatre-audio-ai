from __future__ import annotations

import io
import hashlib
import hmac
import os
import secrets
import json
import csv
import re
import sqlite3
import wave
from pathlib import Path
from typing import Any, Optional

import numpy as np
from fastapi import FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from theatre_ai import acoustics, decision_v2, msc, osc, synth
from theatre_ai.registry_reader import RegistryReader, RegistryUnavailable

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "theatre_sessions.db"
THEATER_DATA_PATH = ROOT / "data" / "virtual_theater" / "virtual_theater_data.csv"
MAX_WAV_BYTES = 50 * 1024 * 1024
MAX_WAV_SAMPLES = 5_000_000
MAX_OSC_FRAME_BYTES = 2_048

app = FastAPI(title="Theatre Audio AI", version="0.1")
app.mount("/static", StaticFiles(directory=ROOT / "app" / "static"), name="static")


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, title TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, data TEXT NOT NULL, token_hash TEXT)"
    )
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(sessions)")}
    if "token_hash" not in columns:
        conn.execute("ALTER TABLE sessions ADD COLUMN token_hash TEXT")
    conn.commit()
    return conn


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verify_session_token(conn: sqlite3.Connection, session_id: str, token: str) -> sqlite3.Row:
    row = conn.execute("SELECT data, token_hash FROM sessions WHERE id=?", (session_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(404, "Session not found")
    stored = row["token_hash"]
    if not token or not stored or not hmac.compare_digest(stored, token_hash(token)):
        conn.close()
        raise HTTPException(403, "Session token is missing or invalid")
    return row


OSC_SPEC = {
    f"/ch/{channel:02d}/mix/fader": [(float, 0.0, 1.0)]
    for channel in range(1, 49)
}


class SessionCreate(BaseModel):
    title: str = Field(default="New theatre session", max_length=120)


class OSCRequest(BaseModel):
    address: str = Field(max_length=128)
    args: list[Any] = Field(max_items=32)


class OSCDecodeRequest(BaseModel):
    hex: str = Field(max_length=MAX_OSC_FRAME_BYTES * 2)


class MSCRequest(BaseModel):
    command: str = Field(max_length=16)
    device_id: int = Field(default=0x7F, ge=0, le=127)
    command_format: int = Field(default=0x7F, ge=0, le=127)
    cue: Optional[str] = Field(default=None, max_length=32)
    cue_list: Optional[str] = Field(default=None, max_length=32)


class EQCut(BaseModel):
    freq_hz: float = Field(ge=20, le=20_000, allow_inf_nan=False)
    q: float = Field(ge=0.1, le=100, allow_inf_nan=False)
    gain_db: float = Field(ge=-60, le=0, allow_inf_nan=False)


class NotchRequest(BaseModel):
    cuts: list[EQCut] = Field(min_items=1, max_items=6)


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)
    message: str = Field(max_length=2048)


@app.middleware("http")
async def require_api_token(request, call_next):
    if request.url.path.startswith("/api/"):
        expected = os.environ.get("THEATRE_AUDIO_API_TOKEN", "")
        supplied = request.headers.get("authorization", "")
        bearer = supplied[7:] if supplied.lower().startswith("bearer ") else ""
        if len(expected) < 32:
            return JSONResponse({"detail": "Server API authentication requires a token of at least 32 characters"}, status_code=503)
        if not bearer or not hmac.compare_digest(expected, bearer):
            return JSONResponse({"detail": "Invalid or missing API bearer token"}, status_code=401)
    return await call_next(request)


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse((ROOT / "app" / "static" / "index.html").read_text())


@app.get("/api/registry/status")
def registry_status():
    try:
        if RegistryReader().health():
            return {"status": "available"}
    except RegistryUnavailable:
        pass
    return JSONResponse({"status": "unavailable"}, status_code=503)


@app.post("/api/session")
def create_session(payload: SessionCreate) -> dict:
    import secrets

    session_id = secrets.token_urlsafe(18)
    session_token = secrets.token_urlsafe(32)
    conn = db()
    conn.execute(
        "INSERT INTO sessions(id,title,data,token_hash) VALUES(?,?,?,?)",
        (session_id, payload.title, json.dumps({"title": payload.title, "messages": [], "artifacts": []}), token_hash(session_token)),
    )
    conn.commit()
    conn.close()
    return {"id": session_id, "title": payload.title, "session_token": session_token}


@app.get("/api/session/{session_id}")
def get_session(session_id: str, x_session_token: str = Header(default="")) -> dict:
    conn = db()
    row = verify_session_token(conn, session_id, x_session_token)
    conn.close()
    return json.loads(row["data"])


@app.post("/api/osc/encode")
def encode_osc(payload: OSCRequest) -> dict:
    try:
        osc.validate_against(payload.address, payload.args, OSC_SPEC)
        frame = osc.encode(payload.address, *payload.args)
        address, decoded = osc.decode(frame)
    except (ValueError, TypeError) as exc:
        raise HTTPException(400, str(exc))
    return {"address": address, "args": decoded, "hex": frame.hex(" "), "bytes": len(frame)}


@app.post("/api/osc/decode")
def decode_osc(payload: OSCDecodeRequest) -> dict:
    try:
        raw = bytes.fromhex(payload.hex)
        if not raw or len(raw) > MAX_OSC_FRAME_BYTES:
            raise ValueError("OSC frame must be between 1 and 2048 bytes")
        address, args = osc.decode(raw)
    except (ValueError, IndexError, UnicodeDecodeError, KeyError) as exc:
        raise HTTPException(400, f"Invalid OSC frame: {exc}")
    return {"address": address, "args": args}


@app.post("/api/msc/build")
def build_msc(payload: MSCRequest) -> dict:
    try:
        frame = msc.build(
            payload.command,
            device_id=payload.device_id,
            command_format=payload.command_format,
            cue=payload.cue,
            cue_list=payload.cue_list,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {"hex": frame.hex(" "), "bytes": len(frame), "command": payload.command}


@app.post("/api/equalization/notch")
def build_notches(payload: NotchRequest) -> dict:
    cuts = [cut.model_dump() if hasattr(cut, "model_dump") else cut.dict() for cut in payload.cuts]
    try:
        result = acoustics.clamp_eq_proposal(cuts)
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(400, f"Invalid EQ proposal: {exc}")
    biquads = [
        {
            "freq_hz": cut["freq_hz"],
            "q": cut["q"],
            "gain_db": cut["gain_db"],
            "coefficients": [
                float(v)
                for v in acoustics.notch_biquad(
                    cut["freq_hz"], cut["q"], cut["gain_db"], 48000
                )[0]
            ],
        }
        for cut in result
    ]
    return {"cuts": result, "biquads": biquads}


@app.post("/api/acoustics/analyze")
async def analyze_audio(file: UploadFile = File(...), rt60_hint: float = 1.2) -> dict:
    if not file.filename or not file.filename.lower().endswith(".wav"):
        raise HTTPException(400, "Upload a .wav file")

    data = bytearray()
    try:
        while chunk := await file.read(1024 * 1024):
            if len(data) + len(chunk) > MAX_WAV_BYTES:
                raise HTTPException(413, "WAV exceeds 50 MB")
            data.extend(chunk)
    finally:
        await file.close()

    try:
        with wave.open(io.BytesIO(data), "rb") as wav:
            channels = wav.getnchannels()
            sample_width = wav.getsampwidth()
            fs = wav.getframerate()
            frame_count = wav.getnframes()
            if not 1 <= channels <= 8:
                raise ValueError("WAV must contain between 1 and 8 channels")
            if not 8_000 <= fs <= 192_000:
                raise ValueError("WAV sample rate must be between 8 kHz and 192 kHz")
            if frame_count * channels > MAX_WAV_SAMPLES:
                raise ValueError("WAV contains too many samples for analysis")
            frames = wav.readframes(frame_count)
        if sample_width not in (2, 4):
            raise ValueError("Only 16-bit or 32-bit WAV samples are supported")
        dtype = np.int16 if sample_width == 2 else np.int32
        arr = np.frombuffer(frames, dtype=dtype).astype(np.float64)
        arr /= float(np.iinfo(dtype).max)
        if channels > 1:
            arr = arr.reshape(-1, channels).mean(axis=1)
    except (wave.Error, EOFError, ValueError) as exc:
        raise HTTPException(400, f"Invalid WAV: {exc}")

    rt60 = float(acoustics.rt60_schroeder(arr, fs))
    gbf_db, ring_hz = acoustics.gain_before_feedback(arr, fs)
    sti = float(acoustics.sti(arr, fs))
    return {
        "filename": file.filename,
        "sample_rate_hz": fs,
        "channels": channels,
        "duration_s": round(len(arr) / fs, 3),
        "rt60_s": None if not np.isfinite(rt60) else round(rt60, 3),
        "sti_estimate": round(sti, 3),
        "gain_before_feedback_db": round(gbf_db, 2),
        "ring_hz": round(ring_hz, 1),
        "limitations": [
            "Synthetic or measured IR data determines the quality of this estimate.",
            "STI is a simplified noise-free estimate and requires calibrated validation.",
            "Gain-before-feedback is magnitude-only and ignores phase.",
        ],
    }


@app.post("/api/synthetic/scenario")
def synthetic_scenario(rt60: float = 1.2, seed: int = 1) -> dict:
    if not 0.2 <= rt60 <= 10:
        raise HTTPException(400, "rt60 must be between 0.2 and 10 seconds")
    rng = np.random.default_rng(seed)
    ir, fs = synth.synth_ir(rt60=rt60, rng=rng)
    result = {
        "rt60_s": round(float(acoustics.rt60_schroeder(ir, fs)), 3),
        "sti_estimate": round(acoustics.sti(ir, fs), 3),
        "gain_before_feedback_db": round(acoustics.gain_before_feedback(ir, fs)[0], 2),
        "ring_hz": round(acoustics.gain_before_feedback(ir, fs)[1], 1),
        "limitations": [
            "This is synthetic decay data, not a measured room response.",
            "STI is simplified and must not be used as a calibrated public-address result.",
        ],
    }
    return result


def chat_action(message: str) -> dict:
    if len(message) > 2048:
        return {"error": "Message must be 2048 characters or fewer."}
    text = message.strip()
    channel_match = re.search(r"\bchannel\s+([0-9]+)\b", text, re.I)
    if channel_match:
        fader_match = re.search(r"\bfader\b", text[channel_match.end():], re.I)
        if fader_match:
            level_text = text[channel_match.end() + fader_match.end():].strip()
            if level_text.lower().startswith("to"):
                level_text = level_text[2:].strip()
            level_chars = []
            decimal_seen = False
            for char in level_text:
                if char.isdigit():
                    level_chars.append(char)
                elif char == ".":
                    if decimal_seen:
                        return {"error": "Fader value must be a valid decimal number."}
                    decimal_seen = True
                    level_chars.append(char)
                elif level_chars:
                    break
                else:
                    continue
            if level_chars and any(char.isdigit() for char in level_chars):
                channel = int(channel_match.group(1))
                level = float("".join(level_chars))
                address = f"/ch/{channel:02d}/mix/fader"
                try:
                    return encode_osc(OSCRequest(address=address, args=[level]))
                except HTTPException as exc:
                    return {"error": exc.detail}

    msc_match = re.search(r"(?:go|fire)\s+(?:cue\s+)?([0-9]+(?:\.[0-9]+)?).*(?:device\s+)?(\d+)?", text, re.I)
    if msc_match:
        cue = msc_match.group(1)
        device = int(msc_match.group(2) or 127)
        if device > 127:
            return {"error": "MSC device ID must be between 0 and 127"}
        return build_msc(MSCRequest(command="GO", device_id=device, cue=cue))

    if re.search(r"notch|feedback|eq", text, re.I):
        numbers = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", text)]
        if len(numbers) >= 3:
            cuts = [{"freq_hz": numbers[0], "gain_db": numbers[1], "q": numbers[2]}]
            return build_notches(NotchRequest(cuts=cuts))
        return {
            "message": "Provide a notch as: frequency, gain dB, and Q (for example 1000 Hz, -9 dB, Q 8)."
        }

    return {
        "message": "Try: \"Set channel 3 fader to 0.75\", \"Fire cue 12.5 on MSC device 1\", or \"Add notch 1000 Hz -9 dB Q 8\"."
    }



@app.post("/api/decision/v2")
async def offline_decision_v2(request: Request) -> dict:
    # Keep the raw candidate JSON intact so duplicate-key and strict numeric
    # validation happen before any model output is interpreted.
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > decision_v2.MAX_BODY_BYTES:
            raise HTTPException(413, "Decision request exceeds the body limit")
        body.extend(chunk)
    try:
        text, candidate = decision_v2.parse_request_body(bytes(body))
    except ValueError as exc:
        raise HTTPException(422, "Invalid decision request") from exc
    return decision_v2.evaluate_decision(text, candidate)


@app.post("/api/chat")
def chat(payload: ChatRequest, x_session_token: str = Header(default="")) -> dict:
    conn = db()
    row = verify_session_token(conn, payload.session_id, x_session_token)
    state = json.loads(row["data"])
    action = chat_action(payload.message)
    state["messages"].append({"role": "user", "content": payload.message})
    state["messages"].append({"role": "assistant", "content": action})
    conn.execute("UPDATE sessions SET data=? WHERE id=?", (json.dumps(state), payload.session_id))
    conn.commit()
    conn.close()
    return action


@app.get("/api/session/{session_id}/export")
def export_session(session_id: str, x_session_token: str = Header(default="")) -> JSONResponse:
    conn = db()
    row = verify_session_token(conn, session_id, x_session_token)
    conn.close()
    return JSONResponse(json.loads(row["data"]), headers={"Content-Disposition": f'attachment; filename="{session_id}.json"'})


def read_theater_rows() -> list[dict[str, str]]:
    if not THEATER_DATA_PATH.exists():
        raise HTTPException(404, "Virtual theater dataset not found")
    with THEATER_DATA_PATH.open(newline="", encoding="utf-8-sig") as source:
        return list(csv.DictReader(source))


@app.get("/api/dataset/summary")
def theater_dataset_summary() -> dict:
    rows = read_theater_rows()
    numeric = ["Head_X", "Head_Y", "Hand_L_X", "Hand_L_Y", "Hand_R_X",
               "Hand_R_Y", "Eye_L_X", "Eye_L_Y", "Pitch", "Energy",
               "Proximity", "Intensity"]
    categorical = ["Emotion", "Gesture_Type", "Interaction"]
    ranges = {}
    for column in numeric:
        values = [float(row[column]) for row in rows]
        ranges[column] = {"min": round(min(values), 4), "max": round(max(values), 4)}
    distributions = {}
    for column in categorical:
        counts: dict[str, int] = {}
        for row in rows:
            label = row[column]
            counts[label] = counts.get(label, 0) + 1
        distributions[column] = dict(sorted(counts.items()))
    return {
        "rows": len(rows),
        "columns": list(rows[0].keys()),
        "numeric_ranges": ranges,
        "categorical_distributions": distributions,
        "modeling_warning": (
            "No actor identity column is present. Do not use random row splits "
            "for actor/identity-generalization claims; join or supply actor IDs "
            "and use actor-disjoint folds."
        ),
    }


@app.get("/api/dataset/rows")
def theater_dataset_rows(offset: int = 0, limit: int = 10) -> dict:
    if offset < 0:
        raise HTTPException(400, "offset must be non-negative")
    if not 1 <= limit <= 100:
        raise HTTPException(400, "limit must be between 1 and 100")
    rows = read_theater_rows()
    return {
        "offset": offset,
        "limit": limit,
        "total": len(rows),
        "rows": rows[offset:offset + limit],
    }
