import pytest

from skillpath.assessment.progress import apply_assessment_scores, apply_course_completion


def test_assessment_replaces_estimated_proficiency():
    current = {"python": 0.2, "sql": 0.4}
    updates = apply_assessment_scores(current, {"python": 0.8})
    assert current["python"] == 0.8
    assert updates[0].previous == 0.2
    assert updates[0].updated == 0.8
    assert updates[0].source == "assessment"


def test_assessment_rejects_out_of_range_score():
    with pytest.raises(ValueError):
        apply_assessment_scores({"python": 0.2}, {"python": 1.2})


def test_course_completion_caps_skill_at_one():
    current = {"python": 0.9}
    updates = apply_course_completion(current, ["python"], [0.5])
    assert current["python"] == 1.0
    assert updates[0].source == "course_completion"
