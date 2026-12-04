import numpy as np
import pytest

from skillpath.assessment.skill_gap import (
    career_readiness,
    estimated_learning_effort,
    existing_strengths,
    job_role_compatibility,
    priority_ranking,
    skill_deficits,
    weighted_skill_gap,
)


def test_over_target_skill_does_not_increase_deficit():
    current = np.array([0.9, 0.2])
    target = np.array([0.5, 0.8])
    assert np.allclose(skill_deficits(current, target), np.array([0.0, 0.6]))


def test_weighted_gap_and_readiness():
    current = np.array([0.5, 0.5])
    target = np.array([1.0, 0.5])
    assert weighted_skill_gap(current, target) == 0.25
    assert career_readiness(current, target) == 75.0


def test_priority_ranking():
    ranking = priority_ranking(
        ("Python", "SQL"),
        np.array([0.2, 0.8]),
        np.array([1.0, 0.8]),
        np.array([1.0, 0.5]),
    )
    assert ranking[0]["skill"] == "Python"


def test_existing_strengths_and_over_target_values():
    strengths = existing_strengths(
        ("Python", "SQL"),
        np.array([0.9, 0.3]),
        np.array([0.5, 0.8]),
    )
    assert strengths == [
        {
            "skill": "Python",
            "current": 0.9,
            "target": 0.5,
            "surplus": 0.4,
        }
    ]


def test_job_role_compatibility_is_weighted_and_bounded():
    compatibility = job_role_compatibility(
        np.array([0.5, 1.0]),
        np.array([1.0, 0.5]),
        np.array([1.0, 1.0]),
    )
    assert compatibility == 75.0
    assert (
        job_role_compatibility(
            np.array([2.0, 1.0]),
            np.array([1.0, 1.0]),
        )
        == 100.0
    )


def test_learning_effort_is_modeled_not_measured():
    effort = estimated_learning_effort(
        np.array([0.5, 0.0]),
        np.array([1.0, 1.0]),
        np.array([1.0, 1.0]),
        hours_per_proficiency_unit=40,
    )
    assert effort["weighted_deficit"] == 0.75
    assert effort["estimated_hours"] == 30.0
    assert effort["basis"] == "modeled_weighted_deficit"


@pytest.mark.parametrize(
    ("weights", "expected"),
    [
        (np.array([-1.0, 1.0]), "non-negative"),
        (np.array([1.0]), "skill vector"),
    ],
)
def test_invalid_weights_are_rejected(weights, expected):
    with pytest.raises(ValueError, match=expected):
        job_role_compatibility(
            np.array([0.5, 0.5]),
            np.array([1.0, 1.0]),
            weights,
        )
