"""Seed the normalized catalog tables from validated source workbooks."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from sqlalchemy import select

from backend.app.database import Base, SessionLocal, engine
from backend.app.models import (
    CourseCatalog,
    CourseSkillMapping,
    JobRole,
    JobSkillRequirement,
    Skill,
)
from skillpath.data.loader import load_dataset_bundle
from skillpath.data.taxonomy import normalize_skill_name


def main() -> None:
    Base.metadata.create_all(bind=engine)
    bundle = load_dataset_bundle(ROOT)
    db = SessionLocal()
    try:
        skill_rows: dict[str, Skill] = {}
        for display_name in bundle.skill_columns:
            canonical = normalize_skill_name(display_name)
            row = db.scalar(select(Skill).where(Skill.skill_id == canonical))
            if row is None:
                row = Skill(skill_id=canonical, display_name=display_name)
                db.add(row)
                db.flush()
            skill_rows[canonical] = row

        for _, role in bundle.jobs.iterrows():
            role_row = db.scalar(select(JobRole).where(JobRole.role_name == role["role_name"]))
            if role_row is None:
                role_row = JobRole(role_name=str(role["role_name"]))
                db.add(role_row)
                db.flush()
            for display_name in bundle.skill_columns:
                skill_row = skill_rows[normalize_skill_name(display_name)]
                proficiency = float(role[display_name])
                existing = db.scalar(
                    select(JobSkillRequirement).where(
                        JobSkillRequirement.job_role_id == role_row.id,
                        JobSkillRequirement.skill_id_db == skill_row.id,
                    )
                )
                if existing is None:
                    db.add(
                        JobSkillRequirement(
                            job_role_id=role_row.id,
                            skill_id_db=skill_row.id,
                            required_proficiency=proficiency,
                        )
                    )

        for _, course in bundle.courses.iterrows():
            course_row = db.scalar(
                select(CourseCatalog).where(CourseCatalog.course_id_external == int(course["course_id"]))
            )
            if course_row is None:
                course_row = CourseCatalog(
                    course_id_external=int(course["course_id"]),
                    course_name=str(course["course_name"]),
                    duration_hours=float(course["duration_hours"]),
                    cost=0.0,
                )
                db.add(course_row)
                db.flush()
            for skill_id_value, effect in zip(course["skill_ids"], course["effects"]):
                skill_row = skill_rows[skill_id_value]
                existing = db.scalar(
                    select(CourseSkillMapping).where(
                        CourseSkillMapping.course_id == course_row.id,
                        CourseSkillMapping.skill_id_db == skill_row.id,
                    )
                )
                if existing is None:
                    db.add(
                        CourseSkillMapping(
                            course_id=course_row.id,
                            skill_id_db=skill_row.id,
                            improvement=float(effect),
                        )
                    )
        db.commit()
        print(f"Seeded {len(bundle.skill_columns)} skills, {len(bundle.jobs)} roles, and {len(bundle.courses)} courses")
    finally:
        db.close()


if __name__ == "__main__":
    main()
