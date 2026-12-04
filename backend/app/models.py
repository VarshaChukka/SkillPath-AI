"""Persistent application models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(200), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    learner_profile: Mapped["LearnerProfile | None"] = relationship(back_populates="user", uselist=False)


class LearnerProfile(Base):
    __tablename__ = "learner_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, index=True)
    target_role: Mapped[str] = mapped_column(String(200), index=True)
    time_budget: Mapped[float] = mapped_column(Float, default=200)
    cost_budget: Mapped[float] = mapped_column(Float, default=0)
    __table_args__ = (
        CheckConstraint("time_budget >= 0", name="ck_learner_time_budget"),
        CheckConstraint("cost_budget >= 0", name="ck_learner_cost_budget"),
    )

    user: Mapped[User] = relationship(back_populates="learner_profile")
    skills: Mapped[list["LearnerSkill"]] = relationship(back_populates="learner")


class LearnerSkill(Base):
    __tablename__ = "learner_skills"
    __table_args__ = (
        UniqueConstraint("learner_id", "skill_id", name="uq_learner_skill"),
        CheckConstraint("proficiency >= 0 AND proficiency <= 1", name="ck_learner_skill_proficiency"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_learner_skill_confidence"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learner_profiles.id"), index=True)
    skill_id: Mapped[str] = mapped_column(String(120), index=True)
    proficiency: Mapped[float] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    source: Mapped[str] = mapped_column(String(50), default="manual")

    learner: Mapped[LearnerProfile] = relationship(back_populates="skills")


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    skill_id: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(200))


class JobRole(Base):
    __tablename__ = "job_roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    role_name: Mapped[str] = mapped_column(String(200), unique=True, index=True)


class JobSkillRequirement(Base):
    __tablename__ = "job_skill_requirements"
    __table_args__ = (UniqueConstraint("job_role_id", "skill_id_db", name="uq_job_skill"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_role_id: Mapped[int] = mapped_column(ForeignKey("job_roles.id"), index=True)
    skill_id_db: Mapped[int] = mapped_column(ForeignKey("skills.id"), index=True)
    required_proficiency: Mapped[float] = mapped_column(Float)


class CourseCatalog(Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id_external: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    course_name: Mapped[str] = mapped_column(String(300))
    duration_hours: Mapped[float] = mapped_column(Float)
    cost: Mapped[float] = mapped_column(Float, default=0)


class CourseSkillMapping(Base):
    __tablename__ = "course_skill_mappings"
    __table_args__ = (UniqueConstraint("course_id", "skill_id_db", name="uq_course_skill"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), index=True)
    skill_id_db: Mapped[int] = mapped_column(ForeignKey("skills.id"), index=True)
    improvement: Mapped[float] = mapped_column(Float)


class CoursePrerequisite(Base):
    __tablename__ = "course_prerequisites"
    __table_args__ = (UniqueConstraint("course_id", "prerequisite_course_id", name="uq_course_prerequisite"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), index=True)
    prerequisite_course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), index=True)


class CourseCompletion(Base):
    __tablename__ = "course_completions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learner_profiles.id"), index=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), index=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Assessment(Base):
    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(300))


class AssessmentAttempt(Base):
    __tablename__ = "assessment_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learner_profiles.id"), index=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id"), index=True)
    score: Mapped[float] = mapped_column(Float)
    attempted_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class LearningRoadmap(Base):
    __tablename__ = "learning_roadmaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learner_profiles.id"), index=True)
    target_role: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class RoadmapActivity(Base):
    __tablename__ = "roadmap_activities"
    __table_args__ = (UniqueConstraint("roadmap_id", "position", name="uq_roadmap_position"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    roadmap_id: Mapped[int] = mapped_column(ForeignKey("learning_roadmaps.id"), index=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    rationale: Mapped[str] = mapped_column(String(1000), default="")


class LearnerProgress(Base):
    __tablename__ = "learner_progress"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learner_profiles.id"), index=True)
    skill_id_db: Mapped[int] = mapped_column(ForeignKey("skills.id"), index=True)
    proficiency: Mapped[float] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(50))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ResumeAnalysis(Base):
    __tablename__ = "resume_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learner_profiles.id"), index=True)
    original_filename: Mapped[str] = mapped_column(String(255))
    text_length: Mapped[int] = mapped_column(Integer)
    analyzed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class RecommendationHistory(Base):
    __tablename__ = "recommendation_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learner_profiles.id"), index=True)
    target_role: Mapped[str] = mapped_column(String(200))
    policy_name: Mapped[str] = mapped_column(String(50))
    checkpoint_version: Mapped[str] = mapped_column(String(100), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
