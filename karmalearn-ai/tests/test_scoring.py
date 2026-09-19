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
