"""SkillPath FastAPI application."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

import numpy as np
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Annotated
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from starlette.middleware.base import BaseHTTPMiddleware

from skillpath.assessment.progress import apply_assessment_scores
from skillpath.career.intelligence import OfflineCareerCatalog
from skillpath.data.loader import load_dataset_bundle
from skillpath.data.taxonomy import normalize_skill_name
from skillpath.nlp.resume import extract_evidence, extract_text, match_skills, semantic_match_skills

from .learning import catalog as study_catalog, plan
from .quiz_bank import BANK
from .config import settings
from .database import Base, engine, get_db
from .middleware.request_context import request_context
from .models import (
    Assessment,
    AssessmentAttempt,
    CourseCatalog,
    CourseCompletion,
    LearnerProfile,
    LearnerProgress,
    LearnerSkill,
    LearningRoadmap,
    RecommendationHistory,
    ResumeAnalysis,
    RoadmapActivity,
    Skill,
    User,
)
from .routes.auth import router as auth_router
from .routes.catalog import router as catalog_router
from .routes.learner import router as learner_router
from .security import get_current_user

Base.metadata.create_all(bind=engine)
bundle = load_dataset_bundle(ROOT)
career_catalog = OfflineCareerCatalog(bundle.jobs, bundle.skill_columns)

app = FastAPI(title="SkillPath AI", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(BaseHTTPMiddleware, dispatch=request_context)
app.include_router(auth_router)
app.include_router(catalog_router)
app.include_router(learner_router)
class GapRequest(BaseModel):
    target_role: str
    proficiency: dict[str, Annotated[float, Field(ge=0, le=1)]]


class AssessmentRequest(BaseModel):
    scores: dict[str, float]


class CourseCompletionRequest(BaseModel):
    course_id: int = Field(gt=0)


class ResumeSkillConfirmation(BaseModel):
    skill_id: str = Field(min_length=1, max_length=120)
    proficiency: float = Field(ge=0.0, le=1.0)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


@app.get("/api/health")
def health() -> dict:
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
        database_status = "ok"
    except SQLAlchemyError:
        database_status = "unavailable"
    return {
        "status": "ok" if database_status == "ok" else "degraded",
        "service": "skillpath-api",
        "database": database_status,
    }


@app.get("/api/courses")
def list_courses(search: str = "") -> list[dict]:
    return [c for c in study_catalog(bundle) if search.lower() in c['course_name'].lower()]


@app.post("/api/career/compatibility")
def career_compatibility(request: GapRequest) -> dict:
    try:
        career_catalog.target_vector(request.target_role)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    normalized = {
        normalize_skill_name(name): float(value)
        for name, value in request.proficiency.items()
    }
    current = np.array(
        [normalized.get(normalize_skill_name(skill), 0.0) for skill in bundle.skill_columns]
    )
    return career_catalog.compatibility(request.target_role, current)


@app.post("/api/recommendations")
def recommendations(request: GapRequest) -> dict:
    try:
        return {"target_role": request.target_role, "roadmap": plan(bundle, request.target_role, request.proficiency), "policy": "greedy"}
    except KeyError:
        raise HTTPException(404, "Unknown target role")


@app.post("/api/roadmaps")
def create_roadmap(
    request: GapRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Persist an owned, duplicate-free roadmap within the learner's constraints."""
    profile = _get_or_create_profile(db, user)
    completed = completed_ids(db, profile)
    try:
        generated = plan(bundle, request.target_role, _learner_skill_map(db, profile), max(0, profile.time_budget - 12*len([i for i in completed if i >= 1001])), completed)
    except KeyError:
        raise HTTPException(404, "Unknown target role")
    profile.target_role = request.target_role
    persisted = LearningRoadmap(
        learner_id=profile.id,
        target_role=request.target_role,
    )
    db.add(persisted)
    db.flush()
    db.add(
        RecommendationHistory(
            learner_id=profile.id,
            target_role=request.target_role,
            policy_name="greedy",
            checkpoint_version="study_catalog_v1",
        )
    )

    positions: set[int] = set()
    for position, activity in enumerate(generated, start=1):
        course_id = int(activity["course_id"])
        if course_id in positions:
            continue
        catalog_row = db.scalar(select(CourseCatalog).where(CourseCatalog.course_id_external == course_id))
        if catalog_row is None:
            catalog_row = CourseCatalog(course_id_external=course_id, course_name=activity["course_name"], duration_hours=activity["duration_hours"], cost=0)
            db.add(catalog_row)
            db.flush()
        positions.add(course_id)
        db.add(
            RoadmapActivity(
                roadmap_id=persisted.id,
                course_id=catalog_row.id,
                position=position,
                rationale=str(activity["why_selected"]),
            )
        )
    db.commit()
    db.refresh(persisted)
    return {
        "roadmap_id": persisted.id,
        "target_role": persisted.target_role,
        "total_duration_hours": float(sum(float(activity["duration_hours"]) for activity in generated)),
        "roadmap": generated, "policy": "greedy",
    }


@app.get("/api/roadmaps")
def list_roadmaps(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """List only roadmaps owned by the authenticated learner."""
    profile = db.scalar(select(LearnerProfile).where(LearnerProfile.user_id == user.id))
    if profile is None:
        return []
    roadmaps = db.scalars(select(LearningRoadmap).where(LearningRoadmap.learner_id == profile.id).order_by(LearningRoadmap.id.desc())).all()
    output = []
    for roadmap in roadmaps:
        activities = db.scalars(
            select(RoadmapActivity).where(RoadmapActivity.roadmap_id == roadmap.id).order_by(RoadmapActivity.position)
        ).all()
        output.append(
            {
                "roadmap_id": roadmap.id,
                "target_role": roadmap.target_role,
                "activities": [
                    {
                        "position": activity.position,
                        "course_database_id": activity.course_id,
                        "course_id": db.get(CourseCatalog, activity.course_id).course_id_external,
                        "course_name": db.get(CourseCatalog, activity.course_id).course_name,
                        "duration_hours": db.get(CourseCatalog, activity.course_id).duration_hours,
                        "why_selected": activity.rationale,
                        "rationale": activity.rationale,
                    }
                    for activity in activities
                ],
            }
        )
    return output


@app.get("/api/progress")
def learner_progress(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Return only the authenticated learner's persisted skill progress."""
    profile = db.scalar(select(LearnerProfile).where(LearnerProfile.user_id == user.id))
    if profile is None:
        return {"learner": None, "skills": [], "completed": [], "history": []}
    skills = db.scalars(select(LearnerSkill).where(LearnerSkill.learner_id == profile.id)).all()
    history = db.scalars(
        select(LearnerProgress)
        .where(LearnerProgress.learner_id == profile.id)
        .order_by(LearnerProgress.updated_at.desc())
        .limit(100)
    ).all()
    return {
        "learner": {
            "target_role": profile.target_role,
            "time_budget": profile.time_budget,
            "cost_budget": profile.cost_budget,
        },
        "skills": [{"skill_id": skill.skill_id, "proficiency": float(skill.proficiency), "source": skill.source} for skill in skills],
        "completed": completed_ids(db, profile),
        "history": [
            {
                "skill_database_id": update.skill_id_db,
                "skill_id": db.get(Skill, update.skill_id_db).skill_id,
                "date": update.updated_at.isoformat(),
                "proficiency": float(update.proficiency),
                "source": update.source,
            }
            for update in history
        ],
    }


@app.get("/api/knowledge-graph")
def knowledge_graph(limit: int = 20) -> dict:
    if limit < 5 or limit > 100:
        raise HTTPException(status_code=422, detail="limit must be between 5 and 100")
    nodes: list[dict] = []
    edges: list[dict] = []
    for course in study_catalog(bundle)[:limit]:
        course_node = f"course:{course['course_id']}"
        nodes.append({"id": course_node, "label": str(course["course_name"]), "type": "course"})
        for skill_id_value in course["skills"]:
            skill_node = f"skill:{skill_id_value}"
            nodes.append({"id": skill_node, "label": skill_id_value.replace("_", " ").title(), "type": "skill"})
            edges.append({"source": course_node, "target": skill_node, "type": "teaches"})

    unique_nodes = {node["id"]: node for node in nodes}
    unique_edges = {(edge["source"], edge["target"]): edge for edge in edges}
    return {
        "nodes": list(unique_nodes.values()),
        "edges": list(unique_edges.values()),
        "source": "skill-specific study module catalog",
    }


@app.get("/api/evaluation-results")
def evaluation_results() -> dict:
    path = ROOT / "results/training_evaluation.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="No evaluation results are available")
    import json

    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["summaries"] = payload.get("comparisons", [])
    return payload


@app.post("/api/resumes/analyze")
async def analyze_resume(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Analyze a PDF or DOCX resume and delete the temporary file after parsing."""
    filename = file.filename or ""
    suffix = Path(filename).suffix.lower()
    if suffix not in {".pdf", ".docx"}:
        raise HTTPException(status_code=415, detail="Resume must be PDF or DOCX")

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    temporary_path = upload_dir / f"{uuid.uuid4().hex}{suffix}"
    written = 0
    max_bytes = settings.max_upload_bytes

    try:
        with temporary_path.open("wb") as output:
            while chunk := await file.read(1024 * 1024):
                written += len(chunk)
                if written > max_bytes:
                    raise HTTPException(status_code=413, detail="Resume exceeds the upload size limit")
                output.write(chunk)

        text = extract_text(temporary_path)
        exact = match_skills(text, list(bundle.skill_columns))
        exact_ids = {item["skill_id"] for item in exact}
        semantic = semantic_match_skills(text, list(bundle.skill_columns))
        matches = exact + [item for item in semantic if item["skill_id"] not in exact_ids]
        evidence = extract_evidence(text)
        profile = _get_or_create_profile(db, user)
        db.add(
            ResumeAnalysis(
                learner_id=profile.id,
                original_filename=Path(filename).name,
                text_length=len(text),
            )
        )
        db.commit()
        return {
            "filename": filename,
            "text_length": len(text),
            "skill_matches": matches,
            "evidence": evidence,
            "requires_manual_confirmation": True,
            "note": "Resume matches are initial estimates, not verified proficiency.",
        }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    finally:
        temporary_path.unlink(missing_ok=True)
        await file.close()


@app.post("/api/resumes/confirm")
def confirm_resume_skill(
    request: ResumeSkillConfirmation,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Persist a learner-confirmed or manually edited resume skill estimate."""
    canonical_ids = {normalize_skill_name(name) for name in bundle.skill_columns}
    if request.skill_id not in canonical_ids:
        raise HTTPException(status_code=422, detail="Unknown skill ID")

    profile = db.scalar(select(LearnerProfile).where(LearnerProfile.user_id == user.id))
    if profile is None:
        profile = LearnerProfile(user_id=user.id, target_role="", time_budget=200.0, cost_budget=0.0)
        db.add(profile)
        db.flush()

    learner_skill = db.scalar(
        select(LearnerSkill).where(
            LearnerSkill.learner_id == profile.id,
            LearnerSkill.skill_id == request.skill_id,
        )
    )
    if learner_skill is None:
        learner_skill = LearnerSkill(
            learner_id=profile.id,
            skill_id=request.skill_id,
            proficiency=request.proficiency,
            confidence=request.confidence,
            source="manual_confirmation",
        )
        db.add(learner_skill)
    else:
        learner_skill.proficiency = request.proficiency
        learner_skill.confidence = request.confidence
        learner_skill.source = "manual_confirmation"
    ref = db.scalar(select(Skill).where(Skill.skill_id == request.skill_id))
    if ref is None:
        ref = Skill(skill_id=request.skill_id, display_name=request.skill_id.replace("_", " ").title())
        db.add(ref)
        db.flush()
    db.add(LearnerProgress(learner_id=profile.id, skill_id_db=ref.id, proficiency=request.proficiency, source="manual_confirmation"))
    db.commit()
    db.refresh(learner_skill)

    return {
        "skill_id": learner_skill.skill_id,
        "proficiency": learner_skill.proficiency,
        "confidence": request.confidence,
        "source": "manual_confirmation",
    }


def _get_or_create_profile(db: Session, user: User) -> LearnerProfile:
    profile = db.scalar(select(LearnerProfile).where(LearnerProfile.user_id == user.id))
    if profile is None:
        profile = LearnerProfile(
            user_id=user.id,
            target_role="",
            time_budget=200.0,
            cost_budget=0.0,
        )
        db.add(profile)
        db.flush()
    return profile


def _learner_skill_map(db: Session, profile: LearnerProfile) -> dict[str, float]:
    rows = db.scalars(select(LearnerSkill).where(LearnerSkill.learner_id == profile.id)).all()
    return {row.skill_id: float(row.proficiency) for row in rows}


def _upsert_skill(db: Session, profile: LearnerProfile, skill_id: str, proficiency: float) -> LearnerSkill:
    row = db.scalar(
        select(LearnerSkill).where(
            LearnerSkill.learner_id == profile.id,
            LearnerSkill.skill_id == skill_id,
        )
    )
    if row is None:
        row = LearnerSkill(
            learner_id=profile.id,
            skill_id=skill_id,
            proficiency=proficiency,
        )
        db.add(row)
    else:
        row.proficiency = proficiency
    db.flush()
    return row


@app.post("/api/assessments/submit")
def submit_assessment(
    request: AssessmentRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    canonical_ids = {normalize_skill_name(name) for name in bundle.skill_columns}
    normalized_scores: dict[str, float] = {}
    for skill_name, score in request.scores.items():
        skill_id_value = normalize_skill_name(skill_name)
        if skill_id_value not in canonical_ids:
            raise HTTPException(status_code=422, detail=f"Unknown skill: {skill_name}")
        normalized_scores[skill_id_value] = float(score)

    profile = _get_or_create_profile(db, user)
    current = _learner_skill_map(db, profile)
    try:
        updates = apply_assessment_scores(current, normalized_scores)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    for update in updates:
        _upsert_skill(db, profile, update.skill_id, update.updated).source = "self_reported"
        skill_row = db.scalar(select(Skill).where(Skill.skill_id == update.skill_id))
        if skill_row is not None:
            db.add(
                LearnerProgress(
                    learner_id=profile.id,
                    skill_id_db=skill_row.id,
                    proficiency=update.updated,
                    source="self_reported",
                )
            )
    assessment_row = db.scalar(select(Assessment).where(Assessment.title == "Learner skill assessment"))
    if assessment_row is None:
        assessment_row = Assessment(title="Learner skill assessment")
        db.add(assessment_row)
        db.flush()
    for update in updates:
        db.add(
            AssessmentAttempt(
                learner_id=profile.id,
                assessment_id=assessment_row.id,
                score=update.updated,
            )
        )
    db.commit()
    return {
        "source": "self_reported",
        "updates": [
            {
                "skill_id": update.skill_id,
                "previous": update.previous,
                "updated": update.updated,
            }
            for update in updates
        ],
    }


@app.post("/api/courses/complete")
def complete_course(
    request: CourseCompletionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    profile = _get_or_create_profile(db, user)
    course = db.scalar(select(CourseCatalog).where(CourseCatalog.course_id_external == request.course_id))
    if course is None or request.course_id < 1001:
        raise HTTPException(404, "Generate a roadmap first")
    owned = db.scalar(select(RoadmapActivity.id).join(LearningRoadmap).where(LearningRoadmap.learner_id == profile.id, RoadmapActivity.course_id == course.id))
    if owned is None:
        raise HTTPException(403, "Course is not in your roadmap")
    if request.course_id not in completed_ids(db, profile):
        db.add(CourseCompletion(learner_id=profile.id, course_id=course.id))
        db.commit()
    return {"course_id": request.course_id, "course_name": course.course_name, "updates": [], "note": "Completion recorded. Take an assessment to update proficiency."}


def completed_ids(db, profile):
    return list(db.scalars(select(CourseCatalog.course_id_external).join(CourseCompletion, CourseCompletion.course_id == CourseCatalog.id).where(CourseCompletion.learner_id == profile.id)).all())


@app.get('/api/skill-catalog')
def skill_catalog():
    return [{"skill_id": normalize_skill_name(n), "label": n} for n in bundle.skill_columns]


@app.get('/api/quizzes')
def quizzes():
    return list(BANK)


@app.get('/api/quizzes/{skill}')
def quiz(skill: str, user: User = Depends(get_current_user)):
    if skill not in BANK:
        raise HTTPException(404, 'Assessment unavailable')
    return [{"id": i, "question": q, "options": options} for i,(q,options,_) in enumerate(BANK[skill])]


class QuizAnswers(BaseModel):
    answers: list[int]


@app.post('/api/quizzes/{skill}')
def grade_quiz(skill: str, request: QuizAnswers, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    questions = BANK.get(skill)
    if not questions or len(request.answers) != len(questions) or any(a not in range(4) for a in request.answers):
        raise HTTPException(422, 'Answer every question')
    score = sum(a == q[2] for a,q in zip(request.answers,questions))/len(questions)
    profile = _get_or_create_profile(db,user)
    row = _upsert_skill(db,profile,skill,score)
    row.source = 'quiz'
    ref = db.scalar(select(Skill).where(Skill.skill_id == skill))
    if ref is None:
        ref = Skill(skill_id=skill, display_name=skill.title()); db.add(ref); db.flush()
    db.add(LearnerProgress(learner_id=profile.id,skill_id_db=ref.id,proficiency=score,source='quiz'))
    assessment = db.scalar(select(Assessment).where(Assessment.title == skill+' diagnostic'))
    if assessment is None:
        assessment = Assessment(title=skill+' diagnostic'); db.add(assessment); db.flush()
    db.add(AssessmentAttempt(learner_id=profile.id,assessment_id=assessment.id,score=score))
    db.commit()
    return {"score": score, "total": len(questions), "correct": round(score*len(questions))}
