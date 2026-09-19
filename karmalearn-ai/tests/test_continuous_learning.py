"""Unit and integration tests verifying the 12-stage Continuous Learning Orchestrator.

Ensures real output chaining between stages:
Assessment -> Evaluation -> Gap Analysis -> Recommendation -> Document ->
RAG -> Grounded Quiz -> Evaluation -> Feedback -> Competency Update ->
Recalculated Gaps -> Re-ranked Recommendation.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.cycle import ContinuousLearningCycleRequest
from app.services.orchestrator import orchestrator

client = TestClient(app)


@pytest.fixture(scope="module")
def default_cycle_request():
    """Standard request fixture using Arun Kumar's baseline profile."""
    return ContinuousLearningCycleRequest(
        learner_id="LEARNER-ARUN-001",
        learner_name="Arun Kumar",
        role="Statistical Officer",
        department="Official Statistics",
        experience_years=4,
        current_competencies={
            "Statistical Analysis": 72.0,
            "Data Visualization": 45.0,
            "Python": 38.0,
            "Data Management": 65.0,
            "Communication": 78.0
        },
        assessment_question_count=10,
        quiz_question_count=5,
        demo_document="sample_docs/Introduction_to_Data_Visualization.pdf",
        answer_strategy="mixed",
        quiz_answer_strategy="perfect"
    )


@pytest.fixture(scope="module")
def executed_cycle(default_cycle_request):
    """Executes the complete continuous capacity building cycle once for module-level tests."""
    return orchestrator.run_continuous_learning_cycle(default_cycle_request)


def test_complete_cycle_succeeds(executed_cycle):
    """Test 1: Complete 12-stage cycle succeeds with valid objects."""
    assert executed_cycle.cycle_status == "completed"
    assert executed_cycle.cycle_id.startswith("CYCLE-")
    assert executed_cycle.assessment is not None
    assert executed_cycle.assessment_result is not None
    assert executed_cycle.initial_competency_analysis is not None
    assert executed_cycle.initial_learning_path is not None
    assert executed_cycle.document_analysis is not None
    assert executed_cycle.rag_retrieval is not None
    assert executed_cycle.quiz is not None
    assert executed_cycle.quiz_result is not None
    assert executed_cycle.ai_feedback is not None
    assert executed_cycle.competency_update is not None
    assert executed_cycle.final_competency_analysis is not None
    assert executed_cycle.updated_learning_path is not None


def test_assessment_output_feeds_competency_analysis(executed_cycle):
    """Test 2: Assessment output is generated, evaluated, and passed forward."""
    assert executed_cycle.assessment_result.assessment_id == executed_cycle.assessment.assessment_id
    assert executed_cycle.assessment_result.total_score > 0
    assert len(executed_cycle.assessment.questions) == 10
    assert len(executed_cycle.initial_competency_analysis.gaps) >= 5


def test_recommendation_uses_actual_gaps(executed_cycle):
    """Test 3: Initial recommendation uses the actual gaps calculated in initial competency analysis."""
    initial_top_gap = executed_cycle.initial_competency_analysis.gaps[0]
    assert initial_top_gap.competency == "Data Visualization"
    assert initial_top_gap.gap == 35.0
    assert initial_top_gap.priority.value == "HIGH"

    initial_top_track = executed_cycle.initial_learning_path.learning_paths[0]
    assert initial_top_track.competency == "Data Visualization"
    assert initial_top_track.priority.value == "HIGH"


def test_document_output_feeds_rag(executed_cycle):
    """Test 4: Document analysis output feeds the RAG retrieval stage."""
    doc_id = executed_cycle.document_analysis.document_id
    assert doc_id.startswith("DOC-")
    assert len(executed_cycle.rag_retrieval) > 0

    for item in executed_cycle.rag_retrieval:
        assert item.chunk_id.startswith(doc_id)
        assert item.similarity_score > 0.0


def test_rag_output_feeds_quiz_generator(executed_cycle):
    """Test 5: RAG chunks and document metadata feed the grounded quiz generator."""
    doc_id = executed_cycle.document_analysis.document_id
    assert executed_cycle.quiz.document_id == doc_id
    assert len(executed_cycle.quiz.questions) == 5

    for q in executed_cycle.quiz.questions:
        assert len(q.source_chunk_ids) > 0
        assert q.source_chunk_ids[0].startswith(doc_id)
        assert q.competency == "Data Visualization"


def test_quiz_result_feeds_competency_update(executed_cycle):
    """Test 6: Quiz evaluation accuracy and question count feed the evidence-based competency update."""
    update = executed_cycle.competency_update
    quiz_res = executed_cycle.quiz_result

    assert update.competency == "Data Visualization"
    assert update.previous_score == 45.0
    assert update.gain_breakdown["accuracy_factor"] == pytest.approx(quiz_res.accuracy_percent / 100.0)
    assert update.learning_gain > 0.0
    assert update.new_score == pytest.approx(update.previous_score + update.learning_gain, 0.1)


def test_competency_update_feeds_second_gap_analysis(executed_cycle):
    """Test 7: Competency update directly feeds the second gap analysis."""
    update = executed_cycle.competency_update

    # Before learning: Data Visualization was 45.0, gap was 35.0 (HIGH)
    # After learning: Data Visualization is 67.0, gap is 13.0 (MEDIUM)
    dv_initial = next(g for g in executed_cycle.initial_competency_analysis.gaps if g.competency == "Data Visualization")
    dv_final = next(g for g in executed_cycle.final_competency_analysis.gaps if g.competency == "Data Visualization")

    assert dv_initial.current_score == 45.0
    assert dv_initial.gap == 35.0
    assert dv_initial.priority.value == "HIGH"

    assert dv_final.current_score == update.new_score
    assert dv_final.current_score == 67.0
    assert dv_final.gap == 13.0
    assert dv_final.priority.value == "MEDIUM"


def test_second_gap_analysis_feeds_second_recommendation(executed_cycle):
    """Test 8: Second gap analysis feeds the updated learning recommendation."""
    final_top_gap = executed_cycle.final_competency_analysis.gaps[0]
    assert final_top_gap.competency == "Python"
    assert final_top_gap.gap == 32.0
    assert final_top_gap.priority.value == "HIGH"

    updated_top_track = executed_cycle.updated_learning_path.learning_paths[0]
    assert updated_top_track.competency == "Python"
    assert updated_top_track.priority.value == "HIGH"


def test_final_recommendation_differs_when_competency_improves(executed_cycle):
    """Test 9: The top recommended learning path shifts after learning mastery is demonstrated."""
    initial_top = executed_cycle.initial_learning_path.learning_paths[0].competency
    updated_top = executed_cycle.updated_learning_path.learning_paths[0].competency

    assert initial_top == "Data Visualization"
    assert updated_top == "Python"
    assert initial_top != updated_top


def test_cycle_returns_completed_status(executed_cycle):
    """Test 10: Successful execution returns status completed with no error message."""
    assert executed_cycle.cycle_status == "completed"
    assert executed_cycle.failed_stage is None
    assert executed_cycle.error_message is None
    assert "completed successfully" in executed_cycle.cycle_summary.lower()


def test_cycle_records_stage_results_and_timings(executed_cycle):
    """Test 11: All 12 stages are tracked with duration, status, and correct execution classifications."""
    assert len(executed_cycle.stage_records) == 12

    expected_stages = [
        ("ASSESSMENT_GENERATION", "AI"),
        ("ASSESSMENT_EVALUATION", "DETERMINISTIC"),
        ("COMPETENCY_ANALYSIS", "HYBRID"),
        ("LEARNING_RECOMMENDATION", "HYBRID"),
        ("DOCUMENT_ANALYSIS", "HYBRID"),
        ("RAG_RETRIEVAL", "AI/SEMANTIC"),
        ("QUIZ_GENERATION", "AI"),
        ("QUIZ_EVALUATION", "DETERMINISTIC"),
        ("AI_FEEDBACK", "AI"),
        ("COMPETENCY_UPDATE", "DETERMINISTIC / MODEL-BASED"),
        ("FINAL_GAP_ANALYSIS", "HYBRID"),
        ("FINAL_RECOMMENDATION", "HYBRID"),
    ]

    for record, (exp_name, exp_type) in zip(executed_cycle.stage_records, expected_stages):
        assert record.stage_name == exp_name
        assert record.execution_type == exp_type
        assert record.status == "completed"
        assert record.duration_ms >= 0.0
        assert record.started_at is not None
        assert record.completed_at is not None

    assert "total_duration_ms" in executed_cycle.timings
    assert executed_cycle.timings["total_duration_ms"] > 0.0


def test_stage_failure_produces_failed_status_correctly():
    """Test 12: Stage failure produces failed status and records the failing stage without unhandled crash."""
    failing_request = ContinuousLearningCycleRequest(
        learner_id="TEST-FAIL-001",
        learner_name="Fail Test",
        demo_document="non_existent_document_file_xyz.pdf"
    )
    result = orchestrator.run_continuous_learning_cycle(failing_request)

    assert result.cycle_status == "failed"
    assert result.failed_stage == "DOCUMENT_ANALYSIS"
    assert result.error_message is not None
    assert "not found" in result.error_message.lower()

    # Stages prior to failure should be completed
    assert result.assessment is not None
    assert result.assessment_result is not None
    assert result.initial_competency_analysis is not None
    assert result.initial_learning_path is not None

    # Stages after failure must be None
    assert result.document_analysis is None
    assert result.quiz is None
    assert result.quiz_result is None
    assert result.competency_update is None


def test_api_learning_cycle_endpoint():
    """Test 13: POST /ai/learning/cycle executes the continuous learning loop through FastAPI."""
    payload = {
        "learner_id": "LEARNER-ARUN-001",
        "learner_name": "Arun Kumar",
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
        "assessment_question_count": 10,
        "quiz_question_count": 5,
        "demo_document": "sample_docs/Introduction_to_Data_Visualization.pdf",
        "answer_strategy": "mixed",
        "quiz_answer_strategy": "perfect"
    }

    response = client.post("/ai/learning/cycle", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["cycle_status"] == "completed"
    assert data["cycle_id"].startswith("CYCLE-")
    assert len(data["stage_records"]) == 12
    assert data["competency_update"]["new_score"] == 67.0
    assert data["initial_learning_path"]["learning_paths"][0]["competency"] == "Data Visualization"
    assert data["updated_learning_path"]["learning_paths"][0]["competency"] == "Python"
