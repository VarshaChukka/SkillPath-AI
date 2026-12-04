"""Learner and progress schemas."""

from pydantic import BaseModel, Field


class LearnerProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    target_role: str | None = Field(default=None, max_length=200)
    time_budget: float | None = Field(default=None, ge=0)
    cost_budget: float | None = Field(default=None, ge=0)


class SkillUpdate(BaseModel):
    skill_id: str = Field(min_length=1, max_length=120)
    proficiency: float = Field(ge=0.0, le=1.0)
