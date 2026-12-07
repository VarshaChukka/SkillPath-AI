
from unittest.mock import patch

from docx import Document

from skillpath.nlp.resume import (
    extract_evidence,
    extract_text,
    match_skills,
    semantic_match_skills,
)


def test_docx_extraction_and_taxonomy_matching(tmp_path):
    path = tmp_path / "resume.docx"

    document = Document()
    document.add_paragraph("Experience")
    document.add_paragraph("Built Python and SQL data pipelines.")
    document.add_paragraph("Projects")
    document.add_paragraph("Machine Learning model deployment.")
    document.save(path)

    text = extract_text(path)

    assert "Python" in text

    matches = match_skills(
        text,
        ["Python", "SQL", "Machine Learning", "Java"],
    )

    assert {item["skill"] for item in matches} == {
        "Python",
        "SQL",
        "Machine Learning",
    }

    evidence = extract_evidence(text)

    assert evidence["experience"]
    assert evidence["projects"]


def test_semantic_match_falls_back_to_exact_when_embeddings_unavailable():
    with patch(
        "skillpath.nlp.resume._load_sentence_transformer",
        side_effect=RuntimeError("Embedding model unavailable"),
    ):
        matches = semantic_match_skills(
            "Python SQL experience",
            ["Python", "SQL", "Java"],
        )

    names = {match["skill"] for match in matches}

    assert names == {"Python", "SQL"}

    assert all(
        match["source"] == "exact_taxonomy_match"
        for match in matches
    )


def test_semantic_matching_preserves_exact_matches():
    import torch

    with patch(
        "skillpath.nlp.resume._load_sentence_transformer"
    ) as mock_loader, patch(
        "sentence_transformers.util.cos_sim",
        return_value=torch.tensor([[0.20, 0.30, 0.10]]),
    ):
        mock_loader.return_value.encode.return_value = None

        matches = semantic_match_skills(
            "Python SQL experience",
            ["Python", "SQL", "Java"],
        )

    assert {match["skill"] for match in matches} == {
        "Python",
        "SQL",
    }


def test_semantic_matching_prevents_duplicate_skills():
    import torch

    with patch(
        "skillpath.nlp.resume._load_sentence_transformer"
    ) as mock_loader, patch(
        "sentence_transformers.util.cos_sim",
        return_value=torch.tensor([[0.95, 0.90, 0.10]]),
    ):
        mock_loader.return_value.encode.return_value = None

        matches = semantic_match_skills(
            "Python SQL experience",
            ["Python", "SQL", "Java"],
        )

    assert len(matches) == 2
    assert {match["skill"] for match in matches} == {
        "Python",
        "SQL",
    }


def test_semantic_matching_discovers_additional_skills():
    import torch

    with patch(
        "skillpath.nlp.resume._load_sentence_transformer"
    ) as mock_loader, patch(
        "sentence_transformers.util.cos_sim",
        return_value=torch.tensor([[0.90, 0.80, 0.10]]),
    ):
        mock_loader.return_value.encode.return_value = None

        matches = semantic_match_skills(
            "Python experience with relational databases",
            ["Python", "SQL", "Java"],
        )

    by_name = {match["skill"]: match for match in matches}

    assert set(by_name) == {"Python", "SQL"}
    assert by_name["Python"]["source"] == "exact_taxonomy_match"
    assert by_name["SQL"]["source"] == "semantic_embedding"


def test_semantic_matching_handles_empty_input():
    assert semantic_match_skills("", ["Python"]) == []
    assert semantic_match_skills("Python experience", []) == []
