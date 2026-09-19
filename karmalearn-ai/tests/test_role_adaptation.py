"""Tests for role-aware assessment generation and zero-baseline initialization."""

import pytest
from app.models.assessment import AssessmentGenerateRequest
from app.services.assessment_service import AssessmentService
from app.services.competency_service import CompetencyService
from app.models.competency import CompetencyAnalyzeRequest


def test_zero_baseline_blueprint_generation():
    """Verify that a learner with zero baseline (all 0.0) gets a balanced foundational blueprint."""
    service = AssessmentService()
    zero_comps = {
        "Statistical Analysis": 0.0,
        "Data Visualization": 0.0,
        "Python": 0.0,
        "Data Management": 0.0,
        "Communication": 0.0,
    }
    required = service.get_role_benchmarks("Statistical Officer")
    blueprint = service.generate_blueprint(
        current_competencies=zero_comps,
        required_competencies=required,
        total_questions=10,
        experience_years=2,
    )
    total_q = sum(
        sum(diffs.values()) for diffs in blueprint.values()
    )
    assert total_q == 10
    # Easy questions should be present for zero baseline
    total_easy = sum(d["easy"] for d in blueprint.values())
    assert total_easy >= 4


def test_role_differentiation_blueprint():
    """Verify different roles get blueprints aligned with their role requirements."""
    service = AssessmentService()
    
    # Survey Field Officer has Survey Design as top competency
    sfo_benchmarks = service.get_role_benchmarks("Survey Field Officer")
    assert "Survey Design" in sfo_benchmarks
    
    # Data Scientist has Python as top competency
    ds_benchmarks = service.get_role_benchmarks("Data Scientist / Technical Officer")
    assert "Python" in ds_benchmarks
    assert ds_benchmarks["Python"] == 85.0
    
    # Zero baseline for Data Scientist should allocate questions to Python
    ds_bp = service.generate_blueprint(
        current_competencies={"Python": 0.0, "Data Management": 0.0},
        required_competencies=ds_benchmarks,
        total_questions=10,
        experience_years=3,
    )
    assert sum(sum(d.values()) for d in ds_bp.values()) == 10
    assert ds_bp["Python"]["easy"] + ds_bp["Python"]["medium"] + ds_bp["Python"]["hard"] >= 2


def test_zero_baseline_end_to_end_generation():
    """Verify end-to-end question generation for a first-time learner with 0 baseline."""
    service = AssessmentService()
    req = AssessmentGenerateRequest(
        role="Statistical Officer",
        designation="Assistant Director",
        learner_id="TEST-LEARNER-ZERO",
        total_questions=10,
        experience_years=2,
        current_competencies={
            "Statistical Analysis": 0.0,
            "Data Visualization": 0.0,
            "Python": 0.0,
            "Data Management": 0.0,
            "Communication": 0.0,
        },
    )
    resp = service.generate_assessment(req)
    assert resp.total_questions == 10
    assert len(resp.questions) == 10
    assert resp.assessment_id is not None
    # Diversity check passes
    question_texts = [q.question for q in resp.questions]
    assert len(set(question_texts)) == len(question_texts)
