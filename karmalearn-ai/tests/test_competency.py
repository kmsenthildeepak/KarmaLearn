"""Tests for Competency Analysis, Priority Detection, and Evidence-Based Updates."""

import pytest
from app.models.competency import (
    CompetencyAnalyzeRequest,
    CompetencyUpdateRequest,
    PriorityLevel,
)
from app.services.competency_service import CompetencyService


@pytest.fixture
def competency_service():
    return CompetencyService()


def test_competency_gap_and_priority_classification(competency_service):
    """Verifies deterministic gap calculation and HIGH/MEDIUM/LOW priority thresholds."""
    current = {
        "Data Visualization": 45.0,  # Req 80 -> gap 35 -> HIGH
        "Python": 38.0,              # Req 70 -> gap 32 -> HIGH
        "Data Management": 65.0,     # Req 75 -> gap 10 -> MEDIUM
        "Statistical Analysis": 72.0,# Req 80 -> gap 8  -> LOW
        "Communication": 78.0        # Req 70 -> gap -8 -> LOW
    }
    req = CompetencyAnalyzeRequest(
        role="Statistical Officer",
        current_scores=current
    )
    res = competency_service.analyze_gaps(req)

    gap_map = {g.competency: g for g in res.gaps}

    # Data Visualization: 80 - 45 = 35 -> HIGH
    assert gap_map["Data Visualization"].gap == 35.0
    assert gap_map["Data Visualization"].priority == PriorityLevel.HIGH

    # Python: 70 - 38 = 32 -> HIGH
    assert gap_map["Python"].gap == 32.0
    assert gap_map["Python"].priority == PriorityLevel.HIGH

    # Data Management: 75 - 65 = 10 -> MEDIUM
    assert gap_map["Data Management"].gap == 10.0
    assert gap_map["Data Management"].priority == PriorityLevel.MEDIUM

    # Statistical Analysis: 80 - 72 = 8 -> LOW
    assert gap_map["Statistical Analysis"].gap == 8.0
    assert gap_map["Statistical Analysis"].priority == PriorityLevel.LOW


def test_evidence_based_competency_update(competency_service):
    """Verifies evidence-based competency updates produce deterministic, bounded gains."""
    # Simulation: Learner scored 100% on a medium 5-question quiz on Data Visualization (before: 45)
    update_req = CompetencyUpdateRequest(
        competency="Data Visualization",
        previous_score=45.0,
        quiz_accuracy=100.0,
        question_difficulty="medium",
        topic_coverage=1.0,
        question_count=5
    )
    res = competency_service.update_competency_from_evidence(update_req)

    assert res.competency == "Data Visualization"
    assert res.previous_score == 45.0
    # Gain should be 22.0 points: 1.0 * 1.0 * 1.0 * 1.0 * min(25, 55 * 0.4 = 22.0) = 22.0
    assert res.learning_gain == 22.0
    assert res.new_score == 67.0
    assert "MVP evidence-based competency update model" in res.model_name


def test_competency_update_bounds_at_ceiling(competency_service):
    """Verifies competency updates never exceed the 100.0 ceiling."""
    update_req = CompetencyUpdateRequest(
        competency="Statistical Analysis",
        previous_score=95.0,
        quiz_accuracy=100.0,
        question_difficulty="hard",
        topic_coverage=1.0,
        question_count=10
    )
    res = competency_service.update_competency_from_evidence(update_req)
    assert res.new_score <= 100.0


def test_data_scientist_four_competencies_isolation(competency_service):
    """Verifies Data Scientist / Technical Officer evaluates only 4 competencies without Communication."""
    current = {
        "Python": 75.0,
        "Data Management": 50.0,
        "Data Visualization": 0.0,
        "Statistical Analysis": 50.0,
    }
    req = CompetencyAnalyzeRequest(
        role="Data Scientist / Technical Officer",
        current_scores=current
    )
    res = competency_service.analyze_gaps(req)

    gap_names = [g.competency for g in res.gaps]
    assert len(gap_names) == 4
    assert "Communication" not in gap_names
    assert set(gap_names) == {"Python", "Data Management", "Data Visualization", "Statistical Analysis"}

    # Check that the dynamic AI summary reflects these exact scores
    assert "Communication" not in res.ai_summary
    assert "78%" not in res.ai_summary
    assert "72%" not in res.ai_summary
    assert "gap of 35 points" not in res.ai_summary
    assert "gap of 32 points" not in res.ai_summary

    # Check that actual scores appear in the summary
    assert "Python (75%)" in res.ai_summary
    assert "Data Visualization (gap of 80 points)" in res.ai_summary


def test_dynamic_ai_summary_reflects_evaluated_scores(competency_service):
    """Verifies dynamic synthesis produces tailored AI summary for arbitrary scores."""
    current = {
        "Statistical Analysis": 90.0,
        "Data Visualization": 30.0,
        "Python": 60.0,
        "Data Management": 85.0,
        "Communication": 65.0,
    }
    req = CompetencyAnalyzeRequest(
        role="Subordinate Statistical Service (SSS)",
        current_scores=current
    )
    res = competency_service.analyze_gaps(req)

    assert "Statistical Analysis (90%)" in res.ai_summary
    assert "Data Visualization (gap of 40 points)" in res.ai_summary


def test_zero_and_negative_gaps_ai_summary_accurate(competency_service):
    """Negative and zero gaps mean exceeding/meeting baseline, and AI summary never prints 'None'."""
    current = {
        "Statistical Analysis": 95.0,
        "Data Visualization": 80.0,
        "Python": 85.0,
        "Data Management": 80.0,
        "Communication": 90.0,
    }
    req = CompetencyAnalyzeRequest(
        role="Statistical Officer",
        current_scores=current,
    )
    res = competency_service.analyze_gaps(req)
    assert all(g.gap <= 0.0 for g in res.gaps)
    assert all(g.priority == "LOW" for g in res.gaps)
    assert "None" not in res.ai_summary
    summary_lower = res.ai_summary.lower()
    assert "satisfy or exceed" in summary_lower or "meet or exceed" in summary_lower

