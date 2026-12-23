"""Deterministic acoustic tools the LLM calls (it never computes these itself).
NOTE: sti() is a simplified, noise-free MTF-based estimate following the IEC 60268-16 structure
(7 octave bands, 14 modulation freqs, male weights). It omits masking/redundancy corrections and
background noise, so validate against a calibrated analyzer (e.g. NTi XL2) before trusting it."""
import numpy as np
from scipy.signal import butter, sosfilt

OCT = [125, 250, 500, 1000, 2000, 4000, 8000]
MODF = 0.63 * 2 ** (np.arange(14) / 3)           # 0.63 ... 12.5 Hz
ALPHA = [0.085, 0.127, 0.230, 0.233, 0.309, 0.224, 0.173]
BETA = [0.085, 0.078, 0.065, 0.011, 0.047, 0.095]

def _band(ir, fs, fc):
    lo, hi = fc / np.sqrt(2), min(fc * np.sqrt(2), fs / 2 * 0.99)
    return sosfilt(butter(4, [lo, hi], btype="band", fs=fs, output="sos"), ir)

def rt60_schroeder(ir, fs, lo_db=-5, hi_db=-25):
    """T20-extrapolated RT60 from Schroeder backward integration."""
    energy = ir ** 2
    if not np.any(energy):
        return float("nan")
    e = np.cumsum(energy[::-1])[::-1]
    edc = 10 * np.log10(e / e[0] + 1e-12)
    t = np.arange(len(ir)) / fs
    m = (edc <= lo_db) & (edc >= hi_db)
    if m.sum() < 10: return float("nan")
    slope, _ = np.polyfit(t[m], edc[m], 1)
    return -60.0 / slope

def rt60_octaves(ir, fs):
    return {fc: rt60_schroeder(_band(ir, fs, fc), fs) for fc in OCT}

def sti(ir, fs):
    t = np.arange(len(ir)) / fs
    mti = []
    for fc in OCT:
        h2 = _band(ir, fs, fc) ** 2
        tot = h2.sum() + 1e-20
        ti = []
        for F in MODF:
            m = np.abs((h2 * np.exp(-2j * np.pi * F * t)).sum()) / tot
            m = min(max(m, 1e-6), 1 - 1e-6)
            snr = np.clip(10 * np.log10(m / (1 - m)), -15, 15)
            ti.append((snr + 15) / 30)
        mti.append(np.mean(ti))
    s = sum(a * m for a, m in zip(ALPHA, mti))
    s -= sum(b * np.sqrt(mti[k] * mti[k + 1]) for k, b in enumerate(BETA))
    return float(np.clip(s, 0, 1))

def gain_before_feedback(ir_loop, fs, nfft=2**15, fband=(100, 8000), safety_db=6.0):
    """Magnitude-only open-loop bound: first instability when loop gain peak reaches 0 dB.
    Returns (usable_headroom_db_after_safety, ring_freq_hz). Conservative: ignores phase."""
    H = np.fft.rfft(ir_loop, nfft); f = np.fft.rfftfreq(nfft, 1 / fs)
    m = (f >= fband[0]) & (f <= fband[1])
    k = np.abs(H[m]).argmax()
    return -20 * np.log10(np.abs(H[m])[k] + 1e-20) - safety_db, float(f[m][k])

def detect_ring_candidates(spectrum_db, freqs, n=3, min_prominence_db=12, neighbor_hz=None):
    """Peak-to-neighbour-average ratio detector (classic PNPR heuristic). Returns [(freq, prominence_db)]."""
    out = []
    for i in range(3, len(spectrum_db) - 3):
        nb = np.r_[spectrum_db[i-3:i], spectrum_db[i+1:i+4]].mean()
        p = spectrum_db[i] - nb
        if spectrum_db[i] == spectrum_db[i-3:i+4].max() and p >= min_prominence_db:
            out.append((float(freqs[i]), float(p)))
    return sorted(out, key=lambda x: -x[1])[:n]

def notch_biquad(f0, q, gain_db, fs):
    """RBJ peaking-EQ coefficients (b, a) for a surgical cut."""
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / fs; al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A]); a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return b / a[0], a / a[0]

def clamp_eq_proposal(cuts, max_cut_db=-9.0, max_notches=6, min_q=4.0):
    """Hard guardrail applied OUTSIDE the model: bounds any proposed feedback-notch set."""
    cuts = sorted(cuts, key=lambda c: c["gain_db"])[:max_notches]
    return [{**c, "gain_db": max(c["gain_db"], max_cut_db), "q": max(c["q"], min_q)} for c in cuts]
