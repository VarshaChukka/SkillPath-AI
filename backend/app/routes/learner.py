"""Learner profile and skill routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import LearnerProfile, LearnerProgress, LearnerSkill, Skill, User
from ..schemas.learner import LearnerProfileUpdate, SkillUpdate
from ..security import get_current_user
from .catalog import service
from skillpath.data.taxonomy import normalize_skill_name

router = APIRouter(prefix="/api/learner", tags=["learner"])


def profile_for(db: Session, user: User) -> LearnerProfile:
    profile = db.scalar(select(LearnerProfile).where(LearnerProfile.user_id == user.id))
    if profile is None:
        profile = LearnerProfile(user_id=user.id, target_role="", time_budget=200.0, cost_budget=0.0)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.get("/profile")
def get_profile(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    profile = profile_for(db, user)
    return {
        "full_name": user.full_name, "email": user.email,
        "target_role": profile.target_role,
        "time_budget": profile.time_budget,
        "cost_budget": profile.cost_budget,
    }


@router.patch("/profile")
def update_profile(
    request: LearnerProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    profile = profile_for(db, user)
    if request.full_name is not None:
        if not request.full_name.strip():
            raise HTTPException(422, "Name cannot be blank")
        user.full_name = request.full_name.strip()
    if request.target_role is not None:
        if request.target_role and request.target_role not in set(service.bundle.jobs.role_name):
            raise HTTPException(422, "Unknown target role")
        profile.target_role = request.target_role
    if request.time_budget is not None:
        profile.time_budget = request.time_budget
    if request.cost_budget is not None:
        profile.cost_budget = request.cost_budget
    db.commit()
    db.refresh(profile)
    return {"full_name": user.full_name, "email": user.email, "target_role": profile.target_role, "time_budget": profile.time_budget, "cost_budget": profile.cost_budget}


@router.get("/skills")
def learner_skills(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    profile = profile_for(db, user)
    rows = db.scalars(select(LearnerSkill).where(LearnerSkill.learner_id == profile.id)).all()
    return [{"skill_id": row.skill_id, "proficiency": float(row.proficiency)} for row in rows]


@router.put("/skills")
def set_learner_skill(
    request: SkillUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    profile = profile_for(db, user)
    if request.skill_id not in {normalize_skill_name(n) for n in service.bundle.skill_columns}:
        raise HTTPException(422, "Unknown skill")
    row = db.scalar(
        select(LearnerSkill).where(
            LearnerSkill.learner_id == profile.id,
            LearnerSkill.skill_id == request.skill_id,
        )
    )
    if row is None:
        row = LearnerSkill(learner_id=profile.id, skill_id=request.skill_id, proficiency=request.proficiency)
        db.add(row)
    else:
        row.proficiency = request.proficiency
    skill_row = db.scalar(select(Skill).where(Skill.skill_id == request.skill_id))
    if skill_row is None:
        skill_row = Skill(skill_id=request.skill_id, display_name=request.skill_id.replace("_", " ").title())
        db.add(skill_row)
        db.flush()
    if skill_row is not None:
        db.add(LearnerProgress(
            learner_id=profile.id,
            skill_id_db=skill_row.id,
            proficiency=request.proficiency,
            source="manual_edit",
        ))
    row.source = "self_reported"
    db.commit()
    db.refresh(row)
    return {"skill_id": row.skill_id, "proficiency": float(row.proficiency)}


@router.delete("/skills/{skill_id}")
def remove_skill(skill_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    profile = profile_for(db, user)
    row = db.scalar(select(LearnerSkill).where(LearnerSkill.learner_id == profile.id, LearnerSkill.skill_id == skill_id))
    if row is None:
        raise HTTPException(404, "Skill not found")
    db.delete(row)
    db.commit()
    return {"removed": skill_id}
