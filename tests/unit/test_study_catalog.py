from pathlib import Path
from backend.app.learning import catalog, plan
from backend.app.quiz_bank import BANK
from skillpath.data.loader import load_dataset_bundle


def test_planner_constraints():
    bundle = load_dataset_bundle(Path(__file__).resolve().parents[2])
    role = bundle.jobs.iloc[0].role_name
    modules = catalog(bundle)
    assert len(modules) == 106
    assert all(len(m['skills']) == 1 for m in modules)
    result = plan(bundle, role, {}, 24)
    assert sum(m['duration_hours'] for m in result) <= 24
    assert all(m['expected_skill_reduction'] > 0 for m in result)
    assert not set(m['course_id'] for m in result) & set(m['course_id'] for m in plan(bundle, role, {}, 24, [m['course_id'] for m in result]))


def test_quiz_bank():
    assert len(BANK) == 6
    assert all(len(qs) == 5 for qs in BANK.values())
    assert all(len(opts) == 4 and 0 <= key < len(opts) for qs in BANK.values() for _,opts,key in qs)
