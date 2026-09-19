"""Tests for Assessment Question Diversity, Pool Rotation, and Generic Template Prevention."""

import pytest
from app.models.assessment import (
    AssessmentGenerateRequest,
    AssessmentQuestion,
    StoredAssessment,
)
from app.services.assessment_service import AssessmentService
from app.services.llm_service import MockLLMProvider
from app.utils.validators import (
    is_generic_template_question,
    normalize_option_set,
    normalize_text,
    validate_assessment_diversity,
    validate_assessment_question,
)


def test_generic_template_detection():
    """Ensures old repetitive generic templates are strictly detected and rejected."""
    old_medium_template = "In official statistical capacity building for Python, which principle governs standard medium-level implementation?"
    old_hard_template = "In official statistical capacity building for Python, which principle governs standard hard-level implementation?"
    old_easy_template = "In official statistical capacity building for Python, which principle governs standard easy-level implementation?"

    assert is_generic_template_question(old_medium_template) is True
    assert is_generic_template_question(old_hard_template) is True
    assert is_generic_template_question(old_easy_template) is True

    # High quality domain questions must NOT be detected as templates
    real_question = "In Python, which built-in data structure is mutable, ordered, and allows duplicate elements?"
    assert is_generic_template_question(real_question) is False


def test_diversity_validator_rejects_duplicate_questions():
    """Tests that validate_assessment_diversity flags exact and normalized duplicate questions."""
    q1 = AssessmentQuestion(
        question_id="Q-PYT-E01",
        question="In Python, which built-in data structure is mutable, ordered, and allows duplicate elements?",
        options=["Tuple", "Set", "List", "FrozenSet"],
        correct_option=2,
        competency="Python",
        subcompetency="Python Basics",
        difficulty="easy",
        weight=1.0,
        explanation="Valid explanation"
    )
    # Exact duplicate with different ID
    q2 = AssessmentQuestion(
        question_id="Q-PYT-E02",
        question="In Python, which built-in data structure is mutable, ordered, and allows duplicate elements?",
        options=["Array", "Dictionary", "Series", "DataFrame"],
        correct_option=0,
        competency="Python",
        subcompetency="Python Basics",
        difficulty="easy",
        weight=1.0,
        explanation="Valid explanation"
    )

    res = validate_assessment_diversity([q1, q2])
    assert res.is_valid is False
    assert any("exact duplicate" in err.lower() for err in res.errors)


def test_diversity_validator_rejects_duplicate_option_signatures():
    """Tests that different questions sharing the exact same option choices are flagged."""
    q1 = AssessmentQuestion(
        question_id="Q-PYT-E01",
        question="What data structure in Python is mutable and ordered?",
        options=["Option Alpha", "Option Beta", "Option Gamma", "Option Delta"],
        correct_option=0,
        competency="Python",
        subcompetency="Python Basics",
        difficulty="easy",
        weight=1.0,
        explanation="Valid explanation"
    )
    q2 = AssessmentQuestion(
        question_id="Q-PYT-E02",
        question="Which data structure in Python is completely different?",
        options=["Option Delta", "Option Alpha", "Option Gamma", "Option Beta"],  # Permuted options
        correct_option=1,
        competency="Python",
        subcompetency="Python Basics",
        difficulty="easy",
        weight=1.0,
        explanation="Valid explanation"
    )

    res = validate_assessment_diversity([q1, q2])
    assert res.is_valid is False
    assert any("identical option set" in err.lower() for err in res.errors)


def test_consecutive_generations_produce_different_assessments():
    """
    Verifies that consecutive generations for the same learner profile:
    1. Yield 10 unique questions within each assessment.
    2. Have 0 duplicates within each assessment.
    3. Rotate questions so Assessment 1 != Assessment 2 and Assessment 2 != Assessment 3.
    """
    svc = AssessmentService(llm_provider=MockLLMProvider())
    req = AssessmentGenerateRequest(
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
        question_count=10
    )

    assessments = [svc.generate_assessment(req) for _ in range(3)]

    for idx, resp in enumerate(assessments, 1):
        assert resp.total_questions == 10
        assert len(resp.questions) == 10

        # Validate diversity within each assessment
        div_val = validate_assessment_diversity(resp.questions)
        assert div_val.is_valid is True, f"Assessment {idx} failed diversity: {div_val.errors}"

        # Verify all question IDs are unique
        qids = [q.question_id for q in resp.questions]
        assert len(set(qids)) == 10

        # Verify no generic template questions
        for q in resp.questions:
            assert not is_generic_template_question(q.question), f"Generic template found in {q.question_id}"

    # Verify rotation across generations
    q_texts_1 = [q.question for q in assessments[0].questions]
    q_texts_2 = [q.question for q in assessments[1].questions]
    q_texts_3 = [q.question for q in assessments[2].questions]

    assert q_texts_1 != q_texts_2, "Assessment 1 and 2 produced identical questions!"
    assert q_texts_2 != q_texts_3, "Assessment 2 and 3 produced identical questions!"


def test_concentrated_python_gap_generates_diverse_questions():
    """
    Regression test for the original bug:
    When Python alone has a large positive gap requiring multiple questions (e.g. 5 easy, 4 med, 1 hard),
    the system must return all unique, domain-specific Python questions with 0 generic duplicates.
    """
    svc = AssessmentService(llm_provider=MockLLMProvider())
    req = AssessmentGenerateRequest(
        role="Statistical Officer",
        department="Official Statistics",
        experience_years=4,
        current_competencies={
            "Statistical Analysis": 80.0,
            "Data Visualization": 80.0,
            "Python": 20.0,  # Only Python has positive gap
            "Data Management": 75.0,
            "Communication": 70.0
        },
        question_count=10
    )

    resp = svc.generate_assessment(req)
    assert resp.total_questions == 10
    assert len(resp.questions) == 10

    # All 10 questions must be for Python
    for q in resp.questions:
        assert q.competency == "Python"
        assert not is_generic_template_question(q.question)

    # 10 unique question texts
    texts = [normalize_text(q.question) for q in resp.questions]
    assert len(set(texts)) == 10

    # 10 unique option sets
    opt_sets = [normalize_option_set(q.options) for q in resp.questions]
    assert len(set(opt_sets)) == 10

    div_val = validate_assessment_diversity(resp.questions)
    assert div_val.is_valid is True


def test_pool_exhaustion_raises_runtime_error():
    """
    Verifies that requesting more questions than available in the pool
    raises a clear RuntimeError rather than silently duplicating questions.
    """
    svc = AssessmentService(llm_provider=MockLLMProvider())
    req = AssessmentGenerateRequest(
        role="Statistical Officer",
        department="Official Statistics",
        experience_years=4,
        current_competencies={
            "Statistical Analysis": 80.0,
            "Data Visualization": 80.0,
            "Python": 10.0,
            "Data Management": 75.0,
            "Communication": 70.0
        },
        question_count=50  # Bank has 24 Python questions, 50 will exceed
    )

    with pytest.raises(RuntimeError) as exc_info:
        svc.generate_assessment(req)

    assert "exhausted" in str(exc_info.value).lower() or "diversity" in str(exc_info.value).lower()


def test_store_assessment_blocks_non_diverse_assessment():
    """Verifies that store_assessment explicitly blocks assessments with duplicate questions."""
    svc = AssessmentService(llm_provider=MockLLMProvider())
    duplicate_questions = [
        AssessmentQuestion(
            question_id=f"Q-PYT-E{i:02d}",
            question="In Python, which built-in data structure is mutable, ordered, and allows duplicate elements?",
            options=["Tuple", "Set", "List", "FrozenSet"],
            correct_option=2,
            competency="Python",
            subcompetency="Python Basics",
            difficulty="easy",
            weight=1.0,
            explanation="Valid explanation"
        ) for i in range(1, 11)
    ]
    blueprint = {"Python": {"easy": 10, "medium": 0, "hard": 0}}
    record = StoredAssessment(
        assessment_id="ASSESS-DUPLICATE-TEST",
        role="Statistical Officer",
        department="Official Statistics",
        learner_context={},
        blueprint=blueprint,
        questions=duplicate_questions,
        created_at="2026-09-11T00:00:00Z"
    )

    with pytest.raises(ValueError) as exc_info:
        svc.store_assessment(record)

    assert "diversity validation failed" in str(exc_info.value)
