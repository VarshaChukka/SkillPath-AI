"""Validated loaders for the audited SkillPath datasets."""

from __future__ import annotations

import json
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import pandas as pd

from .taxonomy import normalize_skill_name


@dataclass(frozen=True)
class DatasetBundle:
    """Loaded and validated source datasets."""

    jobs: pd.DataFrame
    learners: pd.DataFrame
    courses: pd.DataFrame
    skill_columns: tuple[str, ...]
    metadata: dict


def _sha256(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_dataset_bundle(root: Path) -> DatasetBundle:
    """Load the three required workbooks and fail clearly if any source is missing."""
    root = Path(root)
    jobs_path = root / "data/raw/jobs/job_roles_250.xlsx"
    learners_path = root / "data/raw/learners/learners_500.xlsx"
    courses_path = root / "data/raw/courses/courses_60.xlsx"

    missing = [str(p) for p in (jobs_path, learners_path, courses_path) if not p.is_file()]
    if missing:
        raise FileNotFoundError("Required source dataset(s) missing: " + ", ".join(missing))

    jobs = pd.read_excel(jobs_path, engine="openpyxl")
    learners = pd.read_excel(learners_path, engine="openpyxl")
    courses = pd.read_excel(courses_path, engine="openpyxl")

    if "role_name" not in jobs or "learner_id" not in learners or "target_role" not in learners:
        raise ValueError("Learner or job workbook is missing required identifier columns")
    if not {"course_id", "course_name", "skill_index", "improvement", "duration_hours"} <= set(courses):
        raise ValueError("Course workbook is missing required columns")

    skill_columns = tuple(c for c in jobs.columns if c != "role_name")
    if len(skill_columns) != 106:
        raise ValueError(f"Expected 106 job skill columns, found {len(skill_columns)}")
    absent = [c for c in skill_columns if c not in learners.columns]
    if absent:
        raise ValueError("Learner workbook missing job skill columns: " + ", ".join(absent[:10]))

    if jobs.duplicated("role_name").any():
        raise ValueError("Duplicate role_name values found")
    if learners.duplicated("learner_id").any():
        raise ValueError("Duplicate learner_id values found")
    if courses.duplicated("course_id").any():
        raise ValueError("Duplicate course_id values found")

    unknown_targets = sorted(set(learners["target_role"]) - set(jobs["role_name"]))
    if unknown_targets:
        raise ValueError("Learners reference unknown target roles: " + ", ".join(unknown_targets[:10]))

    for frame_name, frame in (("jobs", jobs), ("learners", learners)):
        numeric = frame.loc[:, skill_columns].apply(pd.to_numeric, errors="coerce")
        if numeric.isna().any().any():
            raise ValueError(f"{frame_name} contains non-numeric skill values")
        if ((numeric < 0) | (numeric > 1)).any().any():
            raise ValueError(f"{frame_name} contains skill values outside [0, 1]")

    normalized_courses = courses.copy()
    mapped_skills: list[list[str]] = []
    mapped_effects: list[list[float]] = []

    for row in courses.itertuples(index=False):
        indices = [int(v.strip()) for v in str(row.skill_index).split(",") if v.strip()]
        effects = [float(v.strip()) for v in str(row.improvement).split(",") if v.strip()]
        if len(indices) != len(effects):
            raise ValueError(f"Course {row.course_id} has mismatched skill-index/improvement lengths")
        if any(i < 0 or i >= len(skill_columns) for i in indices):
            raise ValueError(f"Course {row.course_id} references an out-of-range skill index")
        if any(effect < 0 or effect > 1 for effect in effects):
            raise ValueError(f"Course {row.course_id} has an invalid skill improvement")

        mapped_skills.append([normalize_skill_name(skill_columns[i]) for i in indices])
        mapped_effects.append(effects)

    normalized_courses["skill_ids"] = mapped_skills
    normalized_courses["effects"] = mapped_effects
    normalized_courses["duration_hours"] = pd.to_numeric(normalized_courses["duration_hours"], errors="raise")
    if (normalized_courses["duration_hours"] <= 0).any():
        raise ValueError("Course durations must be positive")

    metadata = {
        "job_role_count": len(jobs),
        "learner_count": len(learners),
        "course_count": len(courses),
        "skill_count": len(skill_columns),
        "source_sha256": {
            "jobs": _sha256(jobs_path),
            "learners": _sha256(learners_path),
            "courses": _sha256(courses_path),
        },
        "provenance": {
            "learners": "audited learner profile dataset; synthetic profile status is not established",
            "jobs": "offline validated role requirement dataset",
            "courses": "offline course catalog",
        },
    }

    return DatasetBundle(jobs, learners, normalized_courses, skill_columns, metadata)


def write_metadata(root: Path, metadata: dict) -> Path:
    """Write versioned dataset metadata as JSON."""
    root = Path(root)
    output = root / "data/processed/dataset_metadata.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return output


def write_processed_datasets(root: Path, bundle: DatasetBundle) -> dict[str, Path]:
    """Write reproducible normalized CSV/JSON processed dataset artifacts."""
    root = Path(root)
    output_dir = root / "data/processed"
    output_dir.mkdir(parents=True, exist_ok=True)

    jobs = bundle.jobs.copy()
    learners = bundle.learners.copy()
    courses = bundle.courses.copy()

    jobs.columns = [
        normalize_skill_name(column) if column != "role_name" else "role_name"
        for column in jobs.columns
    ]
    learners_columns = ["learner_id", "target_role"] + [
        normalize_skill_name(column)
        for column in bundle.skill_columns
    ]
    learner_values = learners[["learner_id", "target_role", *bundle.skill_columns]].copy()
    learner_values.columns = learners_columns

    jobs_path = output_dir / "jobs_processed.csv"
    learners_path = output_dir / "learners_processed.csv"
    courses_path = output_dir / "courses_processed.csv"
    jobs.to_csv(jobs_path, index=False)
    learner_values.to_csv(learners_path, index=False)
    courses.to_csv(courses_path, index=False)

    return {
        "jobs": jobs_path,
        "learners": learners_path,
        "courses": courses_path,
    }
