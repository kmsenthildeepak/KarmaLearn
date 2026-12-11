"""Tests for Deterministic Assessment and Quiz Scoring."""

import pytest
from app.models.assessment import (
    AssessmentEvaluateRequest,
    AssessmentQuestion,
)
from app.models.quiz import QuizEvaluateRequest, QuizMCQ
from app.services.scoring_service import ScoringService


@pytest.fixture
def sample_assessment_questions():
    return [
        AssessmentQuestion(
            question_id="Q1",
            question="What is a pie chart best used for in reports?",
            options=["A", "B", "C", "D"],
            correct_option=1,
            competency="Data Visualization",
            subcompetency="Chart Selection",
            difficulty="easy",
            weight=1.0,
            explanation="Explanation 1"
        ),
        AssessmentQuestion(
            question_id="Q2",
            question="When using boxplots, what does IQR represent?",
            options=["A", "B", "C", "D"],
            correct_option=2,
            competency="Data Visualization",
            subcompetency="Statistical Charts and Graphs",
            difficulty="medium",
            weight=1.0,
            explanation="Explanation 2"
        ),
        AssessmentQuestion(
            question_id="Q3",
            question="Which Python data structure is mutable?",
            options=["A", "B", "C", "D"],
            correct_option=0,
            competency="Python",
            subcompetency="Python Basics",
            difficulty="easy",
            weight=1.0,
            explanation="Explanation 3"
        ),
        AssessmentQuestion(
            question_id="Q4",
            question="In Pandas, how to impute missing values?",
            options=["A", "B", "C", "D"],
            correct_option=3,
            competency="Python",
            subcompetency="NumPy and Pandas",
            difficulty="medium",
            weight=1.0,
            explanation="Explanation 4"
        ),
        AssessmentQuestion(
            question_id="Q5",
            question="Which SQL clause filters groups after aggregation?",
            options=["A", "B", "C", "D"],
            correct_option=1,
            competency="Data Management",
            subcompetency="SQL Querying",
            difficulty="medium",
            weight=1.0,
            explanation="Explanation 5"
        ),
    ]


def test_deterministic_assessment_scoring(sample_assessment_questions):
    """
    Simulate user answering:
    Q1: Correct (DV)
    Q2: Incorrect (DV) -> DV = 1/2 = 50%
    Q3: Correct (PY)
    Q4: Incorrect (PY) -> PY = 1/2 = 50%
    Q5: Correct (DM) -> DM = 1/1 = 100%
    Total score = 3/5 = 60%
    """
    answers = {
        "Q1": 1,  # correct
        "Q2": 0,  # incorrect (correct is 2)
        "Q3": 0,  # correct
        "Q4": 1,  # incorrect (correct is 3)
        "Q5": 1   # correct
    }
    req = AssessmentEvaluateRequest(
        assessment_id="TEST-ASSESS-01",
        answers=answers
    )
    result = ScoringService.evaluate_assessment(req, questions=sample_assessment_questions)

    assert result.total_questions == 5
    assert result.correct_count == 3
    assert result.incorrect_count == 2
    assert result.total_score == 3.0
    assert result.accuracy_percent == 60.0

    # Competency-wise check
    assert result.competency_scores["Data Visualization"] == 50.0
    assert result.competency_scores["Python"] == 50.0
    assert result.competency_scores["Data Management"] == 100.0


def test_deterministic_quiz_scoring():
    """Verifies quiz scoring logic."""
    mcqs = [
        QuizMCQ(
            question_id="M1",
            question="What is a histogram used to display in statistics?",
            options=["A", "B", "C", "D"],
            correct_option=1,
            difficulty="easy",
            competency="Data Visualization",
            topic="Histograms",
            explanation="Explanation text",
            source_chunk_ids=["CH1"],
            page_or_slide=1
        ),
        QuizMCQ(
            question_id="M2",
            question="When should a bar chart be preferred to a pie chart?",
            options=["A", "B", "C", "D"],
            correct_option=0,
            difficulty="medium",
            competency="Data Visualization",
            topic="Bar Charts",
            explanation="Explanation text",
            source_chunk_ids=["CH2"],
            page_or_slide=2
        )
    ]
    # Answer M1 correctly, M2 correctly
    req = QuizEvaluateRequest(
        quiz_id="TEST-QUIZ-01",
        answers={"M1": 1, "M2": 0},
        questions=mcqs
    )
    res = ScoringService.evaluate_quiz(req)
    assert res.score == 2.0
    assert res.accuracy_percent == 100.0
    assert res.topic_scores["Histograms"] == 100.0
    assert res.topic_scores["Bar Charts"] == 100.0


def test_assessment_all_correct_all_incorrect_partial_and_unanswered(sample_assessment_questions):
    """Covers 100%, 0%, partial answers, unanswered questions, and question/options inclusion in results."""
    all_correct = AssessmentEvaluateRequest(
        assessment_id="TEST-ALL-OK",
        answers={"Q1": 1, "Q2": 2, "Q3": 0, "Q4": 3, "Q5": 1},
        questions=sample_assessment_questions,
    )
    res_ok = ScoringService.evaluate_assessment(all_correct, questions=all_correct.questions)
    assert res_ok.correct_count == 5
    assert res_ok.unanswered_count == 0
    assert res_ok.accuracy_percent == 100.0
    assert res_ok.question_results[0].question == sample_assessment_questions[0].question
    assert res_ok.question_results[0].options == ["A", "B", "C", "D"]

    all_wrong = AssessmentEvaluateRequest(
        assessment_id="TEST-ALL-WRONG",
        answers={"Q1": 0, "Q2": 0, "Q3": 1, "Q4": 0, "Q5": 0},
    )
    res_bad = ScoringService.evaluate_assessment(all_wrong, questions=sample_assessment_questions)
    assert res_bad.correct_count == 0
    assert res_bad.incorrect_count == 5
    assert res_bad.accuracy_percent == 0.0

    partial = AssessmentEvaluateRequest(
        assessment_id="TEST-PARTIAL",
        answers={"Q3": 0},  # Only Q3 Python answered correctly; Q1,Q2,Q4,Q5 unanswered
    )
    res_part = ScoringService.evaluate_assessment(partial, questions=sample_assessment_questions)
    assert res_part.answered_count == 1
    assert res_part.unanswered_count == 4
    assert res_part.correct_count == 1
    assert res_part.accuracy_percent == 20.0
    assert res_part.competency_scores["Data Visualization"] == 0.0
    assert res_part.competency_scores["Python"] == 50.0


def test_evaluate_assessment_api_fallback_questions_when_store_restarted():
    """Verifies POST /ai/assessment/evaluate works cleanly via fallback request.questions."""
    from fastapi.testclient import TestClient
    from app.core.config import settings
    from app.main import app

    client = TestClient(app, headers={"X-Internal-Service-Key": settings.KARMALEARN_AI_INTERNAL_KEY or ""})
    fallback_q = {
        "question_id": "Q-FALLBACK-01",
        "question": "Which chart compares categories cleanly from a zero baseline?",
        "options": ["Bar chart", "Pie chart", "Bubble chart", "Radar chart"],
        "correct_option": 0,
        "competency": "Data Visualization",
        "subcompetency": "Chart Selection",
        "difficulty": "easy",
        "weight": 1.0,
        "explanation": "Bar charts align category lengths to a zero baseline.",
    }
    resp = client.post(
        "/ai/assessment/evaluate",
        json={
            "assessment_id": "ASSESS-RESTARTED-01",
            "answers": {"Q-FALLBACK-01": 0},
            "questions": [fallback_q],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["correct_count"] == 1
    assert data["accuracy_percent"] == 100.0
    assert data["question_results"][0]["question"] == fallback_q["question"]
    assert data["question_results"][0]["options"] == fallback_q["options"]
