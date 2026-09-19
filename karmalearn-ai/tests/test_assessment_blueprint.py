"""Dedicated pytest tests for Question Blueprint distribution validation and regeneration."""

import pytest
from app.models.assessment import AssessmentGenerateRequest, AssessmentQuestion
from app.services.assessment_service import AssessmentService
from app.services.llm_service import LLMProvider, MockLLMProvider
from app.utils.validators import validate_blueprint_distribution


@pytest.fixture
def assessment_service():
    return AssessmentService(llm_provider=MockLLMProvider())


@pytest.fixture
def demo_request():
    return AssessmentGenerateRequest(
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


def test_exact_competency_distribution(assessment_service, demo_request):
    """Verifies that every competency receives EXACTLY the number of questions in the blueprint."""
    response = assessment_service.generate_assessment(demo_request)
    bp = response.blueprint

    # Count questions per competency in the response
    actual_counts: dict[str, int] = {}
    for q in response.questions:
        actual_counts[q.competency] = actual_counts.get(q.competency, 0) + 1

    for comp, diffs in bp.items():
        expected_cnt = sum(diffs.values())
        act_cnt = actual_counts.get(comp, 0)
        assert act_cnt == expected_cnt, (
            f"Competency '{comp}' mismatch: expected {expected_cnt}, got {act_cnt}"
        )


def test_exact_difficulty_distribution(assessment_service, demo_request):
    """Verifies that every difficulty level receives EXACTLY the number specified in the blueprint."""
    response = assessment_service.generate_assessment(demo_request)
    bp = response.blueprint

    # Count per (competency, difficulty)
    actual_diff_counts: dict[tuple[str, str], int] = {}
    for q in response.questions:
        key = (q.competency, q.difficulty.lower().strip())
        actual_diff_counts[key] = actual_diff_counts.get(key, 0) + 1

    for comp, diffs in bp.items():
        for diff, exp_cnt in diffs.items():
            act_cnt = actual_diff_counts.get((comp, diff.lower().strip()), 0)
            assert act_cnt == exp_cnt, (
                f"Difficulty mismatch for '{comp}' [{diff}]: expected {exp_cnt}, got {act_cnt}"
            )

    # Verify overall difficulty sums
    overall_exp = {"easy": 0, "medium": 0, "hard": 0}
    for diffs in bp.values():
        for d, c in diffs.items():
            overall_exp[d.lower()] += c

    overall_act = {"easy": 0, "medium": 0, "hard": 0}
    for q in response.questions:
        overall_act[q.difficulty.lower()] += 1

    assert overall_act == overall_exp


def test_zero_allocation_competencies(assessment_service, demo_request):
    """Verifies that competencies with zero allocation receive zero questions."""
    response = assessment_service.generate_assessment(demo_request)
    bp = response.blueprint

    zero_allocation_comps = [comp for comp, diffs in bp.items() if sum(diffs.values()) == 0]
    assert "Communication" in zero_allocation_comps

    for q in response.questions:
        assert q.competency not in zero_allocation_comps, (
            f"Question generated for zero-allocation competency '{q.competency}'"
        )


def test_total_question_count(assessment_service):
    """Verifies that exact total question count matches requested count."""
    for count in (5, 8, 10):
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
            question_count=count
        )
        resp = assessment_service.generate_assessment(req)
        assert resp.total_questions == count
        assert len(resp.questions) == count


def test_blueprint_validator_rejects_violation():
    """Unit test for validate_blueprint_distribution checking strict rejection rules."""
    blueprint = {
        "Data Visualization": {"easy": 2, "medium": 1, "hard": 1},
        "Python": {"easy": 2, "medium": 1, "hard": 1},
        "Communication": {"easy": 0, "medium": 0, "hard": 0}
    }

    # Valid list of 8 questions
    valid_questions = [
        AssessmentQuestion(
            question_id=f"Q-DV-E{i}", question=f"DV Easy Question {i}?",
            options=["A", "B", "C", "D"], correct_option=0, competency="Data Visualization",
            subcompetency="Charts", difficulty="easy", weight=1.0, explanation="Exp text"
        ) for i in range(2)
    ] + [
        AssessmentQuestion(
            question_id="Q-DV-M1", question="DV Medium Question 1?",
            options=["A", "B", "C", "D"], correct_option=0, competency="Data Visualization",
            subcompetency="Charts", difficulty="medium", weight=1.0, explanation="Exp text"
        ),
        AssessmentQuestion(
            question_id="Q-DV-H1", question="DV Hard Question 1?",
            options=["A", "B", "C", "D"], correct_option=0, competency="Data Visualization",
            subcompetency="Charts", difficulty="hard", weight=1.0, explanation="Exp text"
        )
    ] + [
        AssessmentQuestion(
            question_id=f"Q-PY-E{i}", question=f"PY Easy Question {i}?",
            options=["A", "B", "C", "D"], correct_option=0, competency="Python",
            subcompetency="Basics", difficulty="easy", weight=1.0, explanation="Exp text"
        ) for i in range(2)
    ] + [
        AssessmentQuestion(
            question_id="Q-PY-M1", question="PY Medium Question 1?",
            options=["A", "B", "C", "D"], correct_option=0, competency="Python",
            subcompetency="Basics", difficulty="medium", weight=1.0, explanation="Exp text"
        ),
        AssessmentQuestion(
            question_id="Q-PY-H1", question="PY Hard Question 1?",
            options=["A", "B", "C", "D"], correct_option=0, competency="Python",
            subcompetency="Basics", difficulty="hard", weight=1.0, explanation="Exp text"
        )
    ]

    # 1. Valid set passes
    res = validate_blueprint_distribution(valid_questions, blueprint, expected_count=8)
    assert res.is_valid is True

    # 2. Violation: Extra question in zero-allocation competency
    invalid_q = list(valid_questions)
    invalid_q[0] = AssessmentQuestion(
        question_id="Q-COMM-01", question="Communication Question?",
        options=["A", "B", "C", "D"], correct_option=0, competency="Communication",
        subcompetency="Writing", difficulty="easy", weight=1.0, explanation="Exp text"
    )
    res_zero = validate_blueprint_distribution(invalid_q, blueprint, expected_count=8)
    assert res_zero.is_valid is False
    assert any("zero allocation" in err for err in res_zero.errors)

    # 3. Violation: Difficulty count mismatch (3 easy, 0 medium for DV)
    invalid_diff = list(valid_questions)
    invalid_diff[2] = AssessmentQuestion(  # change medium to easy
        question_id="Q-DV-E3", question="DV Easy Question 3?",
        options=["A", "B", "C", "D"], correct_option=0, competency="Data Visualization",
        subcompetency="Charts", difficulty="easy", weight=1.0, explanation="Exp text"
    )
    res_diff = validate_blueprint_distribution(invalid_diff, blueprint, expected_count=8)
    assert res_diff.is_valid is False
    assert any("count mismatch" in err for err in res_diff.errors)


class FlakyBlueprintLLM(LLMProvider):
    """Simulates an LLM that violates the blueprint on attempt 1, then succeeds on regeneration (attempt 2)."""

    def __init__(self):
        self.call_count = 0

    @property
    def provider_name(self) -> str:
        return "flaky_test_provider"

    def generate_json(self, prompt: str, system_prompt=None):
        self.call_count += 1
        if self.call_count == 1:
            # Attempt 1: Violates blueprint by including a Communication question and missing a hard Python
            return {
                "questions": [
                    {
                        "question_id": "FLAKY-01",
                        "question": "Invalid Communication Question in attempt 1?",
                        "options": ["A", "B", "C", "D"],
                        "correct_option": 0,
                        "competency": "Communication",  # Violates: Communication has 0 allocation
                        "subcompetency": "Report Writing",
                        "difficulty": "easy",
                        "weight": 1.0,
                        "explanation": "Exp text"
                    }
                ]
            }
        else:
            # Attempt 2 (Regeneration): Returns exact matching blueprint
            mock = MockLLMProvider()
            return mock.generate_json(prompt, system_prompt)

    async def generate_json_async(self, prompt: str, system_prompt=None):
        return self.generate_json(prompt, system_prompt)


def test_regeneration_after_blueprint_violation(demo_request):
    """Verifies that when LLM output violates the blueprint on attempt 1, regeneration is triggered."""
    flaky_provider = FlakyBlueprintLLM()
    service = AssessmentService(llm_provider=flaky_provider)

    resp = service.generate_assessment(demo_request)

    # Verify attempt 1 was rejected and attempt 2 (regeneration) was executed
    assert flaky_provider.call_count >= 2

    # Verify final response strictly adheres to blueprint
    val = validate_blueprint_distribution(
        resp.questions,
        resp.blueprint,
        expected_count=demo_request.question_count
    )
    assert val.is_valid is True
    assert len(resp.questions) == 10
