"""Catalog, career, and skill-gap routes."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..services.catalog_service import CatalogService

ROOT = __import__("pathlib").Path(__file__).resolve().parents[3]
service = CatalogService(ROOT)
router = APIRouter(tags=["career intelligence"])


class GapRequest(BaseModel):
    target_role: str = Field(min_length=1, max_length=200)
    proficiency: dict[str, Annotated[float, Field(ge=0, le=1)]] = Field(default_factory=dict)


class JobDescriptionRequest(BaseModel):
    text: str = Field(min_length=1, max_length=100_000)


@router.get("/api/jobs")
def list_jobs(search: str = "") -> list[dict]:
    return service.catalog.search(search)


@router.post("/api/skill-gap")
def skill_gap(request: GapRequest) -> dict:
    try:
        return service.skill_gap(request.target_role, request.proficiency)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/api/jobs/{role_name}/related")
def related_roles(role_name: str, limit: int = 10) -> dict:
    if limit < 1 or limit > 50:
        raise HTTPException(status_code=422, detail="limit must be between 1 and 50")
    try:
        return {
            "role_name": role_name,
            "related_roles": service.catalog.related_roles(role_name, limit),
        }
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/api/job-descriptions/analyze")
def analyze_description(request: JobDescriptionRequest) -> dict:
    return service.catalog.analyze_job_description(request.text)
