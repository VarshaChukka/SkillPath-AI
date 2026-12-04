"""Safe resume text extraction and deterministic taxonomy matching."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from skillpath.data.taxonomy import normalize_skill_name

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_BYTES = 5 * 1024 * 1024


def extract_text(path: Path) -> str:
    """Extract text from a PDF or DOCX after validating extension and size."""
    path = Path(path)
    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise ValueError("Only PDF and DOCX resume files are supported")
    if not path.is_file():
        raise FileNotFoundError(path)
    if path.stat().st_size > MAX_BYTES:
        raise ValueError("Resume exceeds the 5 MB upload limit")

    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("PDF resume support requires pypdf") from exc
        return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)

    try:
        from docx import Document
    except ImportError as exc:
        raise RuntimeError("DOCX resume support requires python-docx") from exc
    document = Document(str(path))
    return "\n".join(paragraph.text for paragraph in document.paragraphs)


def match_skills(text: str, taxonomy: list[str]) -> list[dict]:
    """Deterministic exact/alias matching; not an exact proficiency estimate."""
    normalized_text = " " + re.sub(r"[^a-z0-9]+", " ", text.lower()) + " "
    matches: list[dict] = []
    for name in taxonomy:
        alias = normalize_skill_name(name)
        display = re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()
        if display and f" {display} " in normalized_text:
            matches.append({"skill": name, "skill_id": alias, "confidence": 0.85, "source": "exact_taxonomy_match"})
    return matches


@lru_cache(maxsize=1)
def _load_sentence_transformer():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def semantic_match_skills(text: str, taxonomy: list[str], threshold: float = 0.65) -> list[dict]:
    """Optional embedding-based fallback for semantically related skills."""
    try:
        from sentence_transformers import util
        model = _load_sentence_transformer()
    except Exception:
        return match_skills(text, taxonomy)

    skill_embeddings = model.encode(taxonomy, normalize_embeddings=True)
    text_embeddings = model.encode([text[:2000]], normalize_embeddings=True)
    similarities = util.cos_sim(text_embeddings, skill_embeddings).cpu().numpy()[0]
    matches = []
    for name, similarity in zip(taxonomy, similarities):
        if float(similarity) >= threshold:
            matches.append({
                "skill": name,
                "skill_id": normalize_skill_name(name),
                "confidence": round(float(similarity), 4),
                "source": "semantic_embedding",
            })
    return matches


def extract_evidence(text: str) -> dict:
    """Extract coarse project and experience sections from normalized resume text."""
    normalized = re.sub(r"\r\n?", "\n", text)
    lines = [line.strip() for line in normalized.splitlines() if line.strip()]

    sections: dict[str, list[str]] = {
        "projects": [],
        "experience": [],
        "education": [],
    }
    current_section: str | None = None
    for line in lines:
        heading = re.sub(r"[^a-z ]", "", line.lower()).strip()
        if heading in {"projects", "project experience", "selected projects"}:
            current_section = "projects"
            continue
        if heading in {"experience", "work experience", "professional experience", "employment"}:
            current_section = "experience"
            continue
        if heading in {"education", "academic background"}:
            current_section = "education"
            continue
        if current_section is not None:
            sections[current_section].append(line)

    return {
        "projects": sections["projects"][:20],
        "experience": sections["experience"][:20],
        "education": sections["education"][:20],
        "source_limitations": (
            "Section extraction is deterministic and does not verify employment dates, "
            "project truthfulness, or exact proficiency."
        ),
    }
