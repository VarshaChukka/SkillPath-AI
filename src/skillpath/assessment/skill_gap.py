"""Mathematically non-negative skill-gap analysis."""

from __future__ import annotations

import numpy as np


def skill_deficits(current: np.ndarray, target: np.ndarray) -> np.ndarray:
    """Calculate missing proficiency; over-target proficiency has zero deficit."""
    current = np.asarray(current, dtype=float)
    target = np.asarray(target, dtype=float)
    if current.shape != target.shape:
        raise ValueError("Current and target skill vectors must have identical shapes")
    return np.maximum(target - current, 0.0)


def weighted_skill_gap(current: np.ndarray, target: np.ndarray, weights: np.ndarray | None = None) -> float:
    """Calculate the weighted sum of normalized missing proficiency."""
    deficits = skill_deficits(current, target)
    if weights is None:
        weights = np.ones_like(deficits)
    weights = np.asarray(weights, dtype=float)
    if weights.shape != deficits.shape:
        raise ValueError("Weights must match the skill vector shape")
    if np.any(weights < 0):
        raise ValueError("Weights must be non-negative")
    weight_sum = float(weights.sum())
    if weight_sum == 0:
        return 0.0
    return float(np.dot(deficits, weights) / weight_sum)


def career_readiness(current: np.ndarray, target: np.ndarray, weights: np.ndarray | None = None) -> float:
    """Return readiness as a bounded percentage, 0 to 100."""
    gap = weighted_skill_gap(current, target, weights)
    return float(np.clip(100.0 * (1.0 - gap), 0.0, 100.0))


def priority_ranking(
    skill_names: tuple[str, ...],
    current: np.ndarray,
    target: np.ndarray,
    weights: np.ndarray | None = None,
) -> list[dict]:
    """Rank missing skills by weighted deficit."""
    deficits = skill_deficits(current, target)
    weights = np.ones_like(deficits) if weights is None else np.asarray(weights, dtype=float)
    rows = [
        {
            "skill": name,
            "current": float(current[i]),
            "target": float(target[i]),
            "deficit": float(deficits[i]),
            "weight": float(weights[i]),
            "priority": float(deficits[i] * weights[i]),
        }
        for i, name in enumerate(skill_names)
        if deficits[i] > 0
    ]
    return sorted(rows, key=lambda row: (-row["priority"], row["skill"]))


def existing_strengths(
    skill_names: tuple[str, ...],
    current: np.ndarray,
    target: np.ndarray,
) -> list[dict]:
    """List skills that meet or exceed the target proficiency."""
    current = np.asarray(current, dtype=float)
    target = np.asarray(target, dtype=float)
    if current.shape != target.shape:
        raise ValueError("Current and target skill vectors must have identical shapes")

    return [
        {
            "skill": name,
            "current": float(current[i]),
            "target": float(target[i]),
            "surplus": float(max(current[i] - target[i], 0.0)),
        }
        for i, name in enumerate(skill_names)
        if target[i] > 0 and current[i] >= target[i]
    ]


def job_role_compatibility(
    current: np.ndarray,
    target: np.ndarray,
    weights: np.ndarray | None = None,
) -> float:
    """Calculate weighted target-skill coverage as a bounded 0-100 percentage."""
    current = np.asarray(current, dtype=float)
    target = np.asarray(target, dtype=float)
    if current.shape != target.shape:
        raise ValueError("Current and target skill vectors must have identical shapes")

    weights = np.asarray(weights if weights is not None else np.ones_like(target), dtype=float)
    if weights.shape != target.shape:
        raise ValueError("Weights must match the skill vector shape")
    if np.any(weights < 0):
        raise ValueError("Weights must be non-negative")

    relevant = target > 0
    if not relevant.any():
        return 100.0 if float(current.max(initial=0.0)) >= 0 else 0.0

    achieved = np.minimum(current[relevant] / np.maximum(target[relevant], 1e-9), 1.0)
    relevant_weights = weights[relevant]
    weight_sum = float(relevant_weights.sum())
    if weight_sum == 0:
        return 100.0 * float(np.mean(achieved))
    score = float(np.dot(achieved, relevant_weights) / weight_sum)
    return float(np.clip(score * 100.0, 0.0, 100.0))


def estimated_learning_effort(
    current: np.ndarray,
    target: np.ndarray,
    weights: np.ndarray | None = None,
    hours_per_proficiency_unit: float = 40.0,
) -> dict:
    """Estimate modeled effort from weighted missing proficiency.

    This is a transparent planning estimate, not a measured learning-time prediction.
    """
    if hours_per_proficiency_unit < 0:
        raise ValueError("hours_per_proficiency_unit must be non-negative")

    deficits = skill_deficits(current, target)
    weights = np.asarray(weights if weights is None else weights, dtype=float)
    if weights.ndim == 0:
        weights = np.ones_like(deficits)
    elif weights.shape != deficits.shape:
        raise ValueError("Weights must match the skill vector shape")
    if np.any(weights < 0):
        raise ValueError("Weights must be non-negative")

    weight_sum = float(weights.sum())
    effective_deficit = float(np.dot(deficits, weights) / weight_sum) if weight_sum > 0 else 0.0
    return {
        "weighted_deficit": effective_deficit,
        "hours_per_proficiency_unit": float(hours_per_proficiency_unit),
        "estimated_hours": float(effective_deficit * hours_per_proficiency_unit),
        "basis": "modeled_weighted_deficit",
    }
