from docx import Document
from fastapi.testclient import TestClient

from backend.app.main import app


def test_health_and_role_search():
    client = TestClient(app)
    assert client.get("/api/health").json()["status"] == "ok"
    jobs = client.get("/api/jobs?search=Machine").json()
    assert jobs


def test_modular_registration_and_login():
    client = TestClient(app)
    email = "modular.verify@example.com"
    register = client.post(
        "/api/auth/register",
        json={"email": email, "password": "StrongPass123", "full_name": "Modular Verify"},
    )
    assert register.status_code in (201, 409)
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    assert login.status_code == 200
    assert login.json()["access_token"]


def test_skill_gap_and_recommendations():
    client = TestClient(app)
    gap = client.post(
        "/api/skill-gap",
        json={"target_role": "Machine Learning Engineer", "proficiency": {}},
    )
    assert gap.status_code == 200
    assert 0 <= gap.json()["readiness"] <= 100
    assert "compatibility" in gap.json()
    assert "strengths" in gap.json()
    assert "estimated_effort" in gap.json()

    recommendations = client.post(
        "/api/recommendations",
        json={"target_role": "Machine Learning Engineer", "proficiency": {}},
    )
    assert recommendations.status_code == 200
    assert recommendations.json()["roadmap"]


def test_resume_upload_requires_authentication():
    client = TestClient(app)
    response = client.post(
        "/api/resumes/analyze",
        files={
            "file": (
                "resume.docx",
                b"not-parsed-by-this-test",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert response.status_code == 401


def test_career_intelligence_endpoints():
    client = TestClient(app)
    related = client.get("/api/jobs/Machine%20Learning%20Engineer/related?limit=5")
    assert related.status_code == 200
    assert len(related.json()["related_roles"]) == 5

    compatibility = client.post(
        "/api/career/compatibility",
        json={"target_role": "Machine Learning Engineer", "proficiency": {}},
    )
    assert compatibility.status_code == 200
    assert 0 <= compatibility.json()["compatibility"] <= 100

    description = client.post(
        "/api/job-descriptions/analyze",
        json={"text": "Python and SQL required for Machine Learning."},
    )
    assert description.status_code == 200
    assert description.json()["live_market_statistics"] is None


def test_adaptive_endpoints_require_authentication():
    client = TestClient(app)
    assessment = client.post("/api/assessments/submit", json={"scores": {"Python": 0.8}})
    completion = client.post("/api/courses/complete", json={"course_id": 1})
    assert assessment.status_code == 401
    assert completion.status_code == 401


def test_persisted_roadmap_and_progress_require_authentication():
    client = TestClient(app)
    create = client.post(
        "/api/roadmaps",
        json={"target_role": "Machine Learning Engineer", "proficiency": {}},
    )
    progress = client.get("/api/progress")
    roadmaps = client.get("/api/roadmaps")
    assert create.status_code == 401
    assert progress.status_code == 401
    assert roadmaps.status_code == 401


def test_knowledge_graph_and_evaluation_endpoints():
    client = TestClient(app)
    graph = client.get("/api/knowledge-graph?limit=20")
    assert graph.status_code == 200
    assert graph.json()["nodes"]
    assert graph.json()["edges"]

    evaluation = client.get("/api/evaluation-results")
    assert evaluation.status_code == 200
    assert evaluation.json()["seed_values"] == [7, 21]


def test_course_catalog_and_trained_recommendations():
    client = TestClient(app)
    courses = client.get("/api/courses?search=Python")
    assert courses.status_code == 200
    assert courses.json()

    recommendations = client.post(
        "/api/recommendations",
        json={"target_role": "Machine Learning Engineer", "proficiency": {}},
    )
    assert recommendations.status_code == 200
    assert recommendations.json()["roadmap"]


def test_authenticated_profile_skills_and_isolation():
    client = TestClient(app)
    email = "workflow.isolation@example.com"
    register = client.post(
        "/api/auth/register",
        json={"email": email, "password": "StrongPass123", "full_name": "Isolation"},
    )
    assert register.status_code in (201, 409)
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    profile = client.patch(
        "/api/learner/profile",
        headers=headers,
        json={"target_role": "Machine Learning Engineer", "time_budget": 120, "cost_budget": 500},
    )
    assert profile.status_code == 200
    assert profile.json()["target_role"] == "Machine Learning Engineer"

    skill = client.put(
        "/api/learner/skills",
        headers=headers,
        json={"skill_id": "python", "proficiency": 0.75},
    )
    assert skill.status_code == 200
    assert skill.json()["proficiency"] == 0.75

    skills = client.get("/api/learner/skills", headers=headers)
    assert skills.status_code == 200
    assert {"skill_id": "python", "proficiency": 0.75} in skills.json()

    progress = client.get("/api/progress", headers=headers)
    assert progress.status_code == 200
    assert progress.json()["learner"]["target_role"] == "Machine Learning Engineer"


def test_resume_analysis_and_manual_confirmation(tmp_path):
    client = TestClient(app)
    email = "resume.workflow@example.com"
    register = client.post(
        "/api/auth/register",
        json={"email": email, "password": "StrongPass123", "full_name": "Resume Workflow"},
    )
    assert register.status_code in (201, 409)
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    resume_path = tmp_path / "resume.docx"
    document = Document()
    document.add_paragraph("Experience")
    document.add_paragraph("Python SQL Machine Learning project experience.")
    document.save(resume_path)

    analysis = client.post(
        "/api/resumes/analyze",
        headers=headers,
        files={
            "file": (
                "resume.docx",
                resume_path.read_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert analysis.status_code == 200
    assert analysis.json()["text_length"] > 0
    assert analysis.json()["skill_matches"]

    confirmation = client.post(
        "/api/resumes/confirm",
        headers=headers,
        json={"skill_id": "python", "proficiency": 0.8, "confidence": 0.85},
    )
    assert confirmation.status_code == 200
    assert confirmation.json()["source"] == "manual_confirmation"
