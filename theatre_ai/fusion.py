"""Calibrated probability fusion for independent modalities."""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize_scalar


def softmax(logits: np.ndarray) -> np.ndarray:
    logits = np.asarray(logits, dtype=np.float64)
    logits = logits - logits.max(axis=1, keepdims=True)
    probabilities = np.exp(logits)
    return probabilities / probabilities.sum(axis=1, keepdims=True)


def fit_temperature(logits: np.ndarray, labels: np.ndarray) -> float:
    """Fit an NLL temperature with a floor of 1.0, so confidence is not sharpened."""
    logits = np.asarray(logits, dtype=np.float64)
    labels = np.asarray(labels, dtype=np.int64)

    def objective(raw_temperature: float) -> float:
        temperature = max(raw_temperature, 1.0)
        probabilities = softmax(logits / temperature)
        selected = probabilities[np.arange(len(labels)), labels]
        return float(-np.log(np.clip(selected, 1e-12, 1.0)).mean())

    result = minimize_scalar(objective, bounds=(1.0, 20.0), method="bounded")
    return float(result.x)


def calibrated_probabilities(logits: np.ndarray, labels: np.ndarray) -> tuple[np.ndarray, float]:
    temperature = fit_temperature(logits, labels)
    return softmax(np.asarray(logits, dtype=np.float64) / temperature), temperature


def validation_tuned_fusion(
    audio_probabilities: np.ndarray,
    visual_probabilities: np.ndarray,
    labels: np.ndarray,
    weights: int = 21,
) -> tuple[float, np.ndarray]:
    """Find an audio/visual probability weight on validation data."""
    audio_probabilities = np.asarray(audio_probabilities, dtype=np.float64)
    visual_probabilities = np.asarray(visual_probabilities, dtype=np.float64)
    labels = np.asarray(labels, dtype=np.int64)
    best_weight = 1.0
    best_accuracy = -1.0
    best_probabilities = audio_probabilities

    for weight in np.linspace(1.0, 0.0, weights):
        probabilities = weight * audio_probabilities + (1.0 - weight) * visual_probabilities
        accuracy = float((probabilities.argmax(axis=1) == labels).mean())
        if accuracy > best_accuracy:
            best_accuracy = accuracy
            best_weight = float(weight)
            best_probabilities = probabilities
    return best_weight, best_probabilities
