"""Integration tests verifying all FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings

AUTH_HEADERS = {"X-Internal-Service-Key": settings.KARMALEARN_AI_INTERNAL_KEY or "pytest-internal-service-key-0123456789"}
client = TestClient(app, headers=AUTH_HEADERS)


def test_health_endpoint():
    """GET /health must return status healthy and provider name."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "llm_provider" in data
    assert data["service"] == "KarmaLearn AI"


def test_root_endpoint():
    """GET / returns service metadata."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "documentation" in data
    assert data["version"] == "1.0.0"


def test_assessment_generate_and_evaluate_api():
    """POST /ai/assessment/generate and POST /ai/assessment/evaluate."""
    gen_payload = {
        "role": "Statistical Officer",
        "department": "Official Statistics",
        "experience_years": 4,
        "current_competencies": {
            "Statistical Analysis": 72.0,
            "Data Visualization": 45.0,
            "Python": 38.0,
            "Data Management": 65.0,
            "Communication": 78.0
        },
        "question_count": 5
    }
    gen_resp = client.post("/ai/assessment/generate", json=gen_payload)
    assert gen_resp.status_code == 200
    gen_data = gen_resp.json()
    assert "assessment_id" in gen_data
    assert len(gen_data["questions"]) == 5

    # Evaluate
    first_q = gen_data["questions"][0]
    eval_payload = {
        "assessment_id": gen_data["assessment_id"],
        "answers": {first_q["question_id"]: first_q["correct_option"]}
    }
    eval_resp = client.post("/ai/assessment/evaluate", json=eval_payload)
    assert eval_resp.status_code == 200
    eval_data = eval_resp.json()
    assert eval_data["total_questions"] == 5
    assert eval_data["answered_count"] == 1
    assert eval_data["correct_count"] == 1


def test_competency_analyze_api():
    """POST /ai/competency/analyze returns gaps and priorities."""
    payload = {
        "role": "Statistical Officer",
        "current_scores": {
            "Statistical Analysis": 72.0,
            "Data Visualization": 45.0,
            "Python": 38.0,
            "Data Management": 65.0,
            "Communication": 78.0
        }
    }
    resp = client.post("/ai/competency/analyze", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["gaps"]) >= 5
    assert "HIGH" in data["priority_summary"]
    assert "ai_summary" in data


def test_competency_update_api():
    """POST /ai/competency/update executes evidence update."""
    payload = {
        "competency": "Data Visualization",
        "previous_score": 45.0,
        "quiz_accuracy": 100.0,
        "question_difficulty": "medium",
        "topic_coverage": 1.0,
        "question_count": 5
    }
    resp = client.post("/ai/competency/update", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["previous_score"] == 45.0
    assert data["new_score"] == 67.0
    assert data["learning_gain"] == 22.0


def test_learning_recommend_api():
    """POST /ai/learning/recommend returns prioritized learning paths."""
    payload = {
        "role": "Statistical Officer",
        "department": "Official Statistics",
        "gaps": {
            "Data Visualization": 35.0,
            "Python": 32.0,
            "Data Management": 10.0
        }
    }
    resp = client.post("/ai/learning/recommend", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["learning_paths"]) > 0
    assert data["total_recommended_hours"] > 0


def test_document_and_quiz_cycle_api():
    """Tests POST /ai/document/analyze, POST /ai/quiz/generate, and POST /ai/quiz/evaluate."""
    sample_pdf = settings.SAMPLE_DOCS_DIR / "Introduction_to_Data_Visualization.pdf"
    if not sample_pdf.exists():
        pytest.skip("Sample PDF not generated.")

    # Upload document
    with open(sample_pdf, "rb") as f:
        doc_resp = client.post(
            "/ai/document/analyze",
            files={"file": ("Introduction_to_Data_Visualization.pdf", f, "application/pdf")}
        )
    assert doc_resp.status_code == 200
    doc_data = doc_resp.json()
    doc_id = doc_data["document_id"]
    assert len(doc_data["topics_detected"]) >= 3

    # Generate quiz
    quiz_payload = {
        "document_id": doc_id,
        "topic": "Data Visualization",
        "competency": "Data Visualization",
        "difficulty": "medium",
        "question_count": 3
    }
    quiz_resp = client.post("/ai/quiz/generate", json=quiz_payload)
    assert quiz_resp.status_code == 200
    quiz_data = quiz_resp.json()
    assert len(quiz_data["questions"]) == 3

    # Evaluate quiz
    answers = {q["question_id"]: q["correct_option"] for q in quiz_data["questions"]}
    q_eval_payload = {
        "quiz_id": quiz_data["quiz_id"],
        "answers": answers,
        "questions": quiz_data["questions"]
    }
    q_eval_resp = client.post("/ai/quiz/evaluate", json=q_eval_payload)
    assert q_eval_resp.status_code == 200
    q_eval_data = q_eval_resp.json()
    assert q_eval_data["score"] == 3.0
    assert q_eval_data["accuracy_percent"] == 100.0
    assert "feedback" in q_eval_data


def test_document_upload_rejects_path_traversal():
    """Verifies attempts to use path traversal in filenames are rejected with HTTP 400."""
    bad_filename = "../../etc/passwd.pdf"
    resp = client.post(
        "/ai/document/analyze",
        files={"file": (bad_filename, b"%PDF-1.4 mock content", "application/pdf")}
    )
    assert resp.status_code == 400
    assert "path traversal" in resp.json()["detail"].lower()


def test_document_upload_rejects_empty_file():
    """Verifies 0-byte file uploads are rejected with HTTP 400."""
    resp = client.post(
        "/ai/document/analyze",
        files={"file": ("empty.pdf", b"", "application/pdf")}
    )
    assert resp.status_code == 400
    assert "empty" in resp.json()["detail"].lower()

