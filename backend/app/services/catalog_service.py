"""Catalog and career data service."""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from skillpath.assessment.skill_gap import (
    career_readiness,
    estimated_learning_effort,
    existing_strengths,
    job_role_compatibility,
    priority_ranking,
    weighted_skill_gap,
)
from skillpath.career.intelligence import OfflineCareerCatalog
from skillpath.data.loader import load_dataset_bundle
from skillpath.data.taxonomy import normalize_skill_name


class CatalogService:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.bundle = load_dataset_bundle(root)
        self.catalog = OfflineCareerCatalog(self.bundle.jobs, self.bundle.skill_columns)

    def skill_gap(self, target_role: str, proficiency: dict[str, float]) -> dict:
        target = self.catalog.target_vector(target_role)
        normalized = {
            normalize_skill_name(name): float(value)
            for name, value in proficiency.items()
        }
        current = np.array(
            [normalized.get(normalize_skill_name(skill), 0.0) for skill in self.bundle.skill_columns],
            dtype=float,
        )
        weights = target / max(float(target.max()), 1e-9)
        deficits = np.maximum(target - current, 0.0)
        return {
            "weighted_gap": weighted_skill_gap(current, target, weights),
            "readiness": career_readiness(current, target, weights),
            "compatibility": job_role_compatibility(current, target, weights),
            "strengths": existing_strengths(self.bundle.skill_columns, current, target),
            "estimated_effort": estimated_learning_effort(current, target, weights),
            "priorities": priority_ranking(self.bundle.skill_columns, current, target, weights),
            "remaining_gap": float(deficits.sum()),
        }
