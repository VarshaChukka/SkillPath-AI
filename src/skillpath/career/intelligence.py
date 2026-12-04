"""Offline career intelligence using the validated role catalog."""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np
import pandas as pd

from skillpath.assessment.skill_gap import job_role_compatibility
from skillpath.nlp.resume import match_skills


class ExternalJobIngestion(ABC):
    """Optional interface for permitted external or public job-data sources."""

    @abstractmethod
    def fetch(self, query: str) -> list[dict]:
        """Fetch normalized job records from an authorized source."""
        raise NotImplementedError


class OfflineCareerCatalog:
    """Career search and compatibility based only on validated local data."""

    def __init__(self, jobs: pd.DataFrame, skill_columns: tuple[str, ...]) -> None:
        if "role_name" not in jobs:
            raise ValueError("Job catalog requires role_name")
        self.jobs = jobs.reset_index(drop=True)
        self.skill_columns = skill_columns

    def search(self, query: str = "", limit: int = 100) -> list[dict]:
        """Search role names in the offline catalog."""
        names = self.jobs["role_name"].astype(str)
        if query:
            mask = names.str.lower().str.contains(query.lower(), regex=False)
            names = names[mask]
        return [{"role_name": name} for name in names.head(limit)]

    def target_vector(self, role_name: str) -> np.ndarray:
        rows = self.jobs.loc[self.jobs["role_name"] == role_name]
        if rows.empty:
            raise KeyError(f"Unknown target role: {role_name}")
        return rows.iloc[0][list(self.skill_columns)].to_numpy(dtype=float)

    def compatibility(self, role_name: str, current: np.ndarray) -> dict:
        target = self.target_vector(role_name)
        weights = target / max(float(target.max()), 1e-9)
        return {
            "role_name": role_name,
            "compatibility": job_role_compatibility(current, target, weights),
            "required_skill_count": int(np.count_nonzero(target > 0)),
        }

    def related_roles(self, role_name: str, limit: int = 10) -> list[dict]:
        """Rank roles by cosine similarity of their target skill vectors."""
        target = self.target_vector(role_name)
        target_norm = float(np.linalg.norm(target))
        results: list[dict] = []
        for name in self.jobs["role_name"].astype(str):
            if name == role_name:
                continue
            candidate = self.target_vector(name)
            denominator = target_norm * float(np.linalg.norm(candidate))
            similarity = 0.0 if denominator == 0 else float(np.dot(target, candidate) / denominator)
            results.append(
                {
                    "role_name": name,
                    "similarity": float(np.clip(similarity, 0.0, 1.0)),
                }
            )
        return sorted(results, key=lambda row: (-row["similarity"], row["role_name"]))[:limit]

    def analyze_job_description(self, text: str) -> dict:
        """Extract exact taxonomy matches from a user-provided job description."""
        matches = match_skills(text, list(self.skill_columns))
        matched_ids = {match["skill_id"] for match in matches}
        return {
            "matched_skills": matches,
            "matched_skill_count": len(matches),
            "source": "user_provided_job_description",
            "live_market_statistics": None,
            "limitations": "Exact taxonomy matching only; no live or scraped market data.",
            "matched_ids": sorted(matched_ids),
        }
