"""Evaluation helpers for preventing identity and speaker leakage."""
from __future__ import annotations

import random
from typing import Iterable, Sequence


def actor_disjoint_folds(
    actor_ids: Sequence[str],
    n_splits: int = 5,
    seed: int = 0,
) -> list[dict[str, list[int]]]:
    """Build actor-disjoint train/test row-index folds.

    Every unique actor is assigned to exactly one test fold. Random clip
    splitting is rejected because it can measure memorization instead of
    transfer to a new actor.
    """
    if n_splits < 2:
        raise ValueError("n_splits must be at least 2")
    unique = sorted(set(actor_ids))
    if len(unique) < n_splits:
        raise ValueError("need at least n_splits unique actors")

    rng = random.Random(seed)
    rng.shuffle(unique)
    buckets = [[] for _ in range(n_splits)]
    for index, actor in enumerate(unique):
        buckets[index % n_splits].append(actor)

    actor_to_rows: dict[str, list[int]] = {}
    for row_index, actor in enumerate(actor_ids):
        actor_to_rows.setdefault(str(actor), []).append(row_index)

    folds = []
    for test_actors in buckets:
        test_set = set(test_actors)
        test_rows = [row for actor in test_actors for row in actor_to_rows[actor]]
        train_rows = [
            row for row, actor in enumerate(actor_ids)
            if str(actor) not in test_set
        ]
        folds.append({
            "train": sorted(train_rows),
            "test": sorted(test_rows),
            "test_actors": sorted(test_actors),
        })
    return folds


def assert_actor_disjoint(folds: Iterable[dict[str, list[int]]], actor_ids: Sequence[str]) -> None:
    """Raise if a fold places an actor on both the train and test side."""
    for fold in folds:
        train_actors = {str(actor_ids[index]) for index in fold["train"]}
        test_actors = {str(actor_ids[index]) for index in fold["test"]}
        overlap = train_actors & test_actors
        if overlap:
            raise ValueError(f"actor leakage detected: {sorted(overlap)}")
