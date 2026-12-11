"""Tests for stored assessment sessions, validation boundaries, and the assessment-to-competency pipeline."""

import pytest
from fastapi.testclient import TestClient
from app.core.config import settings
from app.main import app
from app.models.assessment import (
    AssessmentEvaluateRequest,
    AssessmentGenerateRequest,
    AssessmentQuestion,
)
from app.services.orchestrator import orchestrator
from app.services.scoring_service import ScoringService

client = TestClient(app, headers={"X-Internal-Service-Key": settings.KARMALEARN_AI_INTERNAL_KEY or ""})


@pytest.fixture
def sample_generate_payload():
    return {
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
        "question_count": 10
    }


def test_generated_assessment_is_stored_and_retrievable_by_id(sample_generate_payload):
    """POST /ai/assessment/generate must store assessment; GET /ai/assessment/{id} retrieves it."""
    gen_resp = client.post("/ai/assessment/generate", json=sample_generate_payload)
    assert gen_resp.status_code == 200
    gen_data = gen_resp.json()
    assessment_id = gen_data["assessment_id"]
    assert assessment_id.startswith("ASSESS-")

    # Retrieve by ID via GET endpoint
    get_resp = client.get(f"/ai/assessment/{assessment_id}")
    assert get_resp.status_code == 200
    stored_data = get_resp.json()
    assert stored_data["assessment_id"] == assessment_id
    assert stored_data["role"] == "Statistical Officer"
    assert stored_data["department"] == "Official Statistics"
    assert "learner_context" in stored_data
    assert stored_data["learner_context"]["experience_years"] == 4
    assert "blueprint" in stored_data
    assert "created_at" in stored_data
    assert len(stored_data["questions"]) == 10

    # Also verify retrieval via service
    stored_obj = orchestrator.get_assessment(assessment_id)
    assert stored_obj is not None
    assert stored_obj.assessment_id == assessment_id


def test_valid_assessment_can_be_evaluated_against_stored(sample_generate_payload):
    """POST /ai/assessment/evaluate accepts only assessment_id and answers, evaluating against stored questions."""
    gen_resp = client.post("/ai/assessment/generate", json=sample_generate_payload)
    gen_data = gen_resp.json()
    assessment_id = gen_data["assessment_id"]

    # Build 100% correct answers using generated questions
    answers = {q["question_id"]: q["correct_option"] for q in gen_data["questions"]}

    eval_payload = {
        "assessment_id": assessment_id,
        "answers": answers
    }
    eval_resp = client.post("/ai/assessment/evaluate", json=eval_payload)
    assert eval_resp.status_code == 200
    eval_data = eval_resp.json()

    assert eval_data["assessment_id"] == assessment_id
    assert eval_data["total_questions"] == 10
    assert eval_data["answered_count"] == 10
    assert eval_data["unanswered_count"] == 0
    assert eval_data["correct_count"] == 10
    assert eval_data["incorrect_count"] == 0
    assert eval_data["accuracy_percent"] == 100.0
    assert eval_data["total_score"] == 10.0
    assert eval_data["max_score"] == 10.0
    assert len(eval_data["question_results"]) == 10


def test_invalid_assessment_id_returns_404():
    """Non-existent assessment ID must return HTTP 404 on evaluate and GET."""
    eval_payload = {
        "assessment_id": "ASSESS-NONEXISTENT-999",
        "answers": {"Q1": 0}
    }
    eval_resp = client.post("/ai/assessment/evaluate", json=eval_payload)
    assert eval_resp.status_code == 404
    assert "not found" in eval_resp.json()["detail"].lower()

    get_resp = client.get("/ai/assessment/ASSESS-NONEXISTENT-999")
    assert get_resp.status_code == 404


def test_unknown_question_id_is_rejected(sample_generate_payload):
    """Submitting answers with unknown question ID not in stored assessment must return HTTP 400."""
    gen_resp = client.post("/ai/assessment/generate", json=sample_generate_payload)
    gen_data = gen_resp.json()
    assessment_id = gen_data["assessment_id"]

    eval_payload = {
        "assessment_id": assessment_id,
        "answers": {
            "Q-UNKNOWN-FAKE-ID": 1
        }
    }
    eval_resp = client.post("/ai/assessment/evaluate", json=eval_payload)
    assert eval_resp.status_code == 400
    assert "Unknown question ID" in eval_resp.json()["detail"]


def test_caller_cannot_provide_replacement_questions(sample_generate_payload):
    """Caller must NOT be permitted to inject replacement questions during evaluation."""
    gen_resp = client.post("/ai/assessment/generate", json=sample_generate_payload)
    assessment_id = gen_resp.json()["assessment_id"]

    payload_with_extra = {
        "assessment_id": assessment_id,
        "answers": {},
        "questions": [{"question_id": "FAKE", "question": "fake", "options": ["a", "b", "c", "d"], "correct_option": 0, "competency": "Python", "subcompetency": "Basics", "difficulty": "easy", "weight": 1.0, "explanation": "fake"}]
    }
    eval_resp = client.post("/ai/assessment/evaluate", json=payload_with_extra)
    # Pydantic extra="forbid" rejects unexpected questions field with 422
    assert eval_resp.status_code == 422


def test_missing_answer_is_handled(sample_generate_payload):
    """Questions omitted from answers are handled as unanswered without error."""
    gen_resp = client.post("/ai/assessment/generate", json=sample_generate_payload)
    gen_data = gen_resp.json()
    assessment_id = gen_data["assessment_id"]
    questions = gen_data["questions"]

    # Only answer first 6 questions; leave last 4 unanswered
    answers = {q["question_id"]: q["correct_option"] for q in questions[:6]}

    eval_payload = {
        "assessment_id": assessment_id,
        "answers": answers
    }
    eval_resp = client.post("/ai/assessment/evaluate", json=eval_payload)
    assert eval_resp.status_code == 200
    eval_data = eval_resp.json()

    assert eval_data["total_questions"] == 10
    assert eval_data["answered_count"] == 6
    assert eval_data["unanswered_count"] == 4
    assert eval_data["correct_count"] == 6
    assert eval_data["incorrect_count"] == 4
    assert eval_data["accuracy_percent"] == 60.0

    # Unanswered questions should have user_answer=None and is_correct=False
    results_by_id = {r["question_id"]: r for r in eval_data["question_results"]}
    for q in questions[6:]:
        qid = q["question_id"]
        assert results_by_id[qid]["user_answer"] is None
        assert results_by_id[qid]["is_correct"] is False


def test_competency_wise_score_is_correct():
    """Verifies deterministic competency-wise percentage calculation."""
    questions = [
        AssessmentQuestion(
            question_id="Q-DV-01",
            question="Question on data visualization basics?",
            options=["A", "B", "C", "D"],
            correct_option=0,
            competency="Data Visualization",
            subcompetency="Charts",
            difficulty="easy",
            weight=1.0,
            explanation="Explanation text"
        ),
        AssessmentQuestion(
            question_id="Q-DV-02",
            question="Question on data visualization advanced?",
            options=["A", "B", "C", "D"],
            correct_option=1,
            competency="Data Visualization",
            subcompetency="Dashboards",
            difficulty="hard",
            weight=1.0,
            explanation="Explanation text"
        ),
        AssessmentQuestion(
            question_id="Q-PY-01",
            question="Question on Python dictionaries?",
            options=["A", "B", "C", "D"],
            correct_option=2,
            competency="Python",
            subcompetency="Basics",
            difficulty="easy",
            weight=1.0,
            explanation="Explanation text"
        ),
        AssessmentQuestion(
            question_id="Q-PY-02",
            question="Question on Pandas vectorization?",
            options=["A", "B", "C", "D"],
            correct_option=3,
            competency="Python",
            subcompetency="Pandas",
            difficulty="hard",
            weight=1.0,
            explanation="Explanation text"
        ),
    ]

    # Data Visualization: 2/2 correct = 100%
    # Python: 1/2 correct (Q-PY-01 correct, Q-PY-02 wrong) = 50%
    req = AssessmentEvaluateRequest(
        assessment_id="TEST-COMPETENCY-SCORING",
        answers={
            "Q-DV-01": 0,
            "Q-DV-02": 1,
            "Q-PY-01": 2,
            "Q-PY-02": 0  # wrong
        }
    )
    res = ScoringService.evaluate_assessment(req, questions=questions)
    assert res.competency_scores["Data Visualization"] == 100.0
    assert res.competency_scores["Python"] == 50.0
    assert res.accuracy_percent == 75.0
    assert res.difficulty_scores["easy"] == 100.0
    assert res.difficulty_scores["hard"] == 50.0


def test_complete_orchestrated_pipeline(sample_generate_payload):
    """Verifies complete orchestration method: generate_assessment() -> evaluate_assessment() -> analyze_competencies()."""
    gen_req = AssessmentGenerateRequest(**sample_generate_payload)

    # First generate assessment to get question IDs
    gen_res = orchestrator.generate_assessment(gen_req)
    assessment_id = gen_res.assessment_id
    assert assessment_id.startswith("ASSESS-")

    # Answer all questions correctly
    answers = {q.question_id: q.correct_option for q in gen_res.questions}

    # Run the full pipeline
    result = orchestrator.run_assessment_to_competency_pipeline(
        generate_request=gen_req,
        answers=answers
    )

    assert "assessment_id" in result
    assert "blueprint" in result
    assert "evaluation" in result
    assert "competency_analysis" in result
    assert "gaps" in result
    assert "priority_summary" in result

    eval_res = result["evaluation"]
    assert eval_res.accuracy_percent == 100.0
    assert eval_res.total_questions == 10

    comp_res = result["competency_analysis"]
    assert len(comp_res.gaps) >= 5
    assert hasattr(comp_res, "priority_summary")
