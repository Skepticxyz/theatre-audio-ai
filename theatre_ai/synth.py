"""Synthetic data: room IRs (no external deps), closed-loop feedback scenarios, verified SFT examples."""
import json, random
import numpy as np
from . import acoustics, osc, msc

def synth_ir(rt60=1.2, fs=48000, length_s=None, direct_db=0.0, n_modes=0, rng=None):
    """Exponentially decaying noise tail + direct path (+ optional strong modes). Crude but controllable;
    swap for pyroomacoustics / measured IRs (OpenAIR, BUT ReverbDB) when available."""
    rng = rng or np.random.default_rng()
    n = int((length_s or max(rt60 * 1.5, 0.5)) * fs)
    t = np.arange(n) / fs
    tail = rng.standard_normal(n) * 10 ** (-3 * t / rt60)      # -60 dB at t = rt60
    tail[: int(0.005 * fs)] = 0
    ir = tail * 0.05
    ir[int(0.002 * fs)] += 10 ** (direct_db / 20)
    for _ in range(n_modes):
        f0 = rng.uniform(100, 400)
        ir += 0.02 * np.sin(2 * np.pi * f0 * t) * 10 ** (-3 * t / (rt60 * 1.5))
    return ir, fs

def feedback_scenario(rng):
    """Random mic->speaker->mic loop whose loop gain is rescaled to a realistic target headroom
    (0-25 dB before instability), so ground-truth GBF is physically meaningful. Mic polar/leakage is folded into the IR."""
    ir, fs = synth_ir(rt60=rng.uniform(0.4, 2.5), direct_db=rng.uniform(-45, -25),
                      n_modes=int(rng.integers(0, 4)), rng=rng)
    raw, _ = acoustics.gain_before_feedback(ir, fs, safety_db=0.0)
    target = rng.uniform(0, 25)
    ir_loop = ir * 10 ** ((raw - target) / 20)
    gbf, f = acoustics.gain_before_feedback(ir_loop, fs)          # includes default 6 dB safety margin
    return {"rt60_s": round(float(acoustics.rt60_schroeder(ir, fs)), 3),
            "sti": round(acoustics.sti(ir, fs), 3), "gbf_db": round(float(gbf), 2),
            "headroom_before_safety_db": round(float(target), 2), "ring_hz": round(f, 1)}

def sft_examples(n=200, seed=0):
    """Templated tool-calling examples whose answers are computed by the deterministic tools (auto-verified)."""
    r = random.Random(seed); out = []
    for _ in range(n):
        kind = r.choice(["msc", "osc", "eqclamp"])
        if kind == "msc":
            cue = f"{r.randint(1, 400)}" + (f".{r.randint(1,9)}" if r.random() < .3 else "")
            raw = msc.build("GO", device_id=r.randint(0, 15), cue=cue)
            out.append({"messages": [
                {"role": "user", "content": f"Fire cue {cue} on MSC device {raw[2]}."},
                {"role": "assistant", "tool_call": {"name": "msc_build", "arguments":
                    {"command": "GO", "device_id": raw[2], "cue": cue}}},
                {"role": "tool", "content": raw.hex(" ")}]})
        elif kind == "osc":
            ch, lvl = r.randint(1, 48), round(r.uniform(0, 1), 3)
            addr = f"/ch/{ch:02d}/mix/fader"
            out.append({"messages": [
                {"role": "user", "content": f"Set channel {ch} fader to {lvl} (normalized)."},
                {"role": "assistant", "tool_call": {"name": "osc_encode", "arguments": {"address": addr, "args": [lvl]}}},
                {"role": "tool", "content": osc.encode(addr, lvl).hex()}]})
        else:
            cuts = [{"freq_hz": r.randint(200, 6000), "gain_db": -r.randint(3, 20), "q": r.choice([2, 4, 8, 16])}
                    for _ in range(r.randint(1, 9))]
            out.append({"messages": [
                {"role": "user", "content": f"Apply feedback notches: {json.dumps(cuts)}"},
                {"role": "assistant", "tool_call": {"name": "clamp_eq_proposal", "arguments": {"cuts": cuts}}},
                {"role": "tool", "content": json.dumps(acoustics.clamp_eq_proposal(cuts))}]})
    return out
