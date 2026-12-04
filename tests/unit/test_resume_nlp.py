from docx import Document

from skillpath.nlp.resume import extract_evidence, extract_text, match_skills, semantic_match_skills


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
    matches = match_skills(text, ["Python", "SQL", "Machine Learning", "Java"])
    assert {item["skill"] for item in matches} == {"Python", "SQL", "Machine Learning"}
    evidence = extract_evidence(text)
    assert evidence["experience"]
    assert evidence["projects"]


def test_semantic_match_falls_back_to_exact_when_embeddings_unavailable():
    matches = semantic_match_skills(
        "Python SQL experience",
        ["Python", "SQL", "Java"],
    )
    names = {match["skill"] for match in matches}
    assert "Python" in names
    assert "SQL" in names
