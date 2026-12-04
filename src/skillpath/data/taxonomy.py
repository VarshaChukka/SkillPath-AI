"""Stable skill identifiers and alias normalization."""

from __future__ import annotations

import re

DEFAULT_ALIASES = {
    "c++": "cpp",
    "c#": "c_sharp",
    "machine learning": "machine_learning",
    "ml": "machine_learning",
    "deep learning": "deep_learning",
    "dl": "deep_learning",
    "natural language processing": "nlp",
    "computer vision": "computer_vision",
    "cv": "computer_vision",
    "artificial intelligence": "artificial_intelligence",
    "ai": "artificial_intelligence",
}


def skill_id(name: str) -> str:
    """Convert a display skill name to a stable snake-case identifier."""
    normalized = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    normalized = re.sub(r"_+", "_", normalized)
    return normalized


def normalize_skill_name(name: str) -> str:
    """Normalize an alias or display name to a canonical skill identifier."""
    key = re.sub(r"\s+", " ", name.strip().lower())
    return DEFAULT_ALIASES.get(key, skill_id(key))
