from sqlalchemy import inspect

from backend.app.database import engine
from backend.app.models import (
    LearnerProfile,
    LearnerSkill,
)


def test_normalized_database_tables_exist():
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    assert {"users", "learner_profiles", "learner_skills", "recommendation_history", "resume_analyses"} <= tables


def test_database_constraints_are_declared():
    learner_constraints = {constraint.name for constraint in LearnerSkill.__table__.constraints}
    profile_constraints = {constraint.name for constraint in LearnerProfile.__table__.constraints}
    assert "ck_learner_skill_proficiency" in learner_constraints
    assert "ck_learner_skill_confidence" in learner_constraints
    assert "ck_learner_time_budget" in profile_constraints
