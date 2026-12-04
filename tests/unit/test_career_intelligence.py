from pathlib import Path

import numpy as np

from skillpath.career.intelligence import OfflineCareerCatalog
from skillpath.data.loader import load_dataset_bundle


def test_offline_career_search_and_related_roles():
    root = Path(__file__).resolve().parents[2]
    bundle = load_dataset_bundle(root)
    catalog = OfflineCareerCatalog(bundle.jobs, bundle.skill_columns)

    roles = catalog.search("Machine Learning")
    assert roles
    related = catalog.related_roles("Machine Learning Engineer", limit=5)
    assert len(related) == 5
    assert all(0 <= role["similarity"] <= 1 for role in related)


def test_compatibility_and_job_description():
    root = Path(__file__).resolve().parents[2]
    bundle = load_dataset_bundle(root)
    catalog = OfflineCareerCatalog(bundle.jobs, bundle.skill_columns)

    compatibility = catalog.compatibility(
        "Machine Learning Engineer",
        np.zeros(len(bundle.skill_columns)),
    )
    assert 0 <= compatibility["compatibility"] <= 100
    assert compatibility["required_skill_count"] > 0

    analysis = catalog.analyze_job_description("We need Python, SQL, and Machine Learning experience.")
    names = {match["skill"] for match in analysis["matched_skills"]}
    assert {"Python", "SQL", "Machine Learning"} <= names
    assert analysis["live_market_statistics"] is None
