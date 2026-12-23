"""Eval harness: exact-match scoring for safety-critical facts. Hallucination = any mismatch."""
from .schemas import ConnectorRecord

def score_pinouts(gold: list[ConnectorRecord], predicted: dict) -> dict:
    """predicted: {(connector, device): {pin:int -> signal:str}}. Only human-verified gold is scored."""
    gold = [g for g in gold if g.verified_by]
    total = wrong = missing = 0
    for g in gold:
        pred = predicted.get((g.connector, g.device))
        for p in g.pins:
            total += 1
            if pred is None or p.pin not in pred: missing += 1
            elif pred[p.pin].strip().lower() != p.signal.strip().lower(): wrong += 1
    return {"pins_scored": total, "wrong": wrong, "missing": missing,
            "hallucination_rate": wrong / total if total else None,
            "coverage": 1 - missing / total if total else None}

def score_regression(pairs, tol):
    """pairs: [(predicted, truth)], e.g. STI (tol .03) or GBF dB. Returns MAE and within-tolerance rate."""
    errs = [abs(p - t) for p, t in pairs]
    return {"n": len(errs), "mae": sum(errs) / len(errs), "within_tol": sum(e <= tol for e in errs) / len(errs)}

def score_bytes(pred_hex: str, gold_hex: str) -> bool:
    return pred_hex.replace(" ", "").lower() == gold_hex.replace(" ", "").lower()
