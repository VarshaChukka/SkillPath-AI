"""Adaptive learner progress updates from assessments and course completions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np


@dataclass(frozen=True)
class ProgressUpdate:
    """A single learner proficiency update."""

    skill_id: str
    previous: float
    updated: float
    source: str


def apply_assessment_scores(
    current: dict[str, float],
    scores: dict[str, float],
) -> list[ProgressUpdate]:
    """Replace proficiencies with explicit assessment values in [0, 1]."""
    updates: list[ProgressUpdate] = []
    for skill_id, raw_score in scores.items():
        score = float(raw_score)
        if score < 0 or score > 1:
            raise ValueError(f"Assessment score for {skill_id} must be within [0, 1]")
        previous = float(current.get(skill_id, 0.0))
        current[skill_id] = score
        updates.append(ProgressUpdate(skill_id, previous, score, "assessment"))
    return updates


def apply_course_completion(
    current: dict[str, float],
    skill_ids: Iterable[str],
    effects: Iterable[float],
) -> list[ProgressUpdate]:
    """Apply simulated course effects only after recorded course completion."""
    updates: list[ProgressUpdate] = []
    for skill_id, raw_effect in zip(skill_ids, effects):
        effect = float(raw_effect)
        if effect < 0:
            raise ValueError("Course skill effects must be non-negative")
        previous = float(current.get(skill_id, 0.0))
        updated = float(np.clip(previous + effect, 0.0, 1.0))
        current[skill_id] = updated
        updates.append(ProgressUpdate(skill_id, previous, updated, "course_completion"))
    return updates
