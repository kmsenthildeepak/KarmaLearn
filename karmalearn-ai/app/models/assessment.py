"""Pydantic schemas for Assessment generation and deterministic evaluation."""

from typing import Any, Optional
from pydantic import BaseModel, Field


class DifficultyDistribution(BaseModel):
    """Distribution of question difficulties within a competency."""
    easy: int = 0
    medium: int = 0
    hard: int = 0


class AssessmentQuestion(BaseModel):
    """Standardized competency-tagged assessment question."""
    question_id: str = Field(..., description="Unique question identifier, e.g. Q-DV-001")
    question: str = Field(..., min_length=10, description="Question text")
    options: list[str] = Field(..., min_length=4, max_length=4, description="Exactly four choices")
    correct_option: int = Field(..., ge=0, le=3, description="Zero-based index of correct option (0-3)")
    competency: str = Field(..., description="Framework competency tag")
    subcompetency: str = Field(..., description="Subcompetency or topic area")
    difficulty: str = Field(..., description="Difficulty level: easy, medium, hard")
    weight: float = Field(default=1.0, gt=0, description="Question score weight")
    explanation: str = Field(..., min_length=5, description="Pedagogical explanation of correct choice")


class AssessmentGenerateRequest(BaseModel):
    """Request payload for generating role-aligned assessment."""
    role: str = Field("Statistical Officer", description="Cadre or job designation")
    department: str = Field("Official Statistics", description="Government department/division")
    experience_years: int = Field(4, ge=0, description="Years of professional experience")
    designation: Optional[str] = Field(None, description="Official job designation")
    learner_id: Optional[str] = Field(None, description="Learner unique identifier")
    current_competencies: dict[str, float] = Field(
        default_factory=lambda: {
            "Statistical Analysis": 72.0,
            "Data Visualization": 45.0,
            "Python": 38.0,
            "Data Management": 65.0,
            "Communication": 78.0
        },
        description="Current baseline or self-assessed competency scores (0-100)"
    )
    question_count: int = Field(10, ge=3, le=50, description="Total target number of assessment questions")


class AssessmentGenerateResponse(BaseModel):
    """Response payload containing generated assessment blueprint and questions."""
    assessment_id: str
    role: str
    department: str
    blueprint: dict[str, dict[str, int]]
    total_questions: int
    questions: list[AssessmentQuestion]


class StoredAssessment(BaseModel):
    """Persisted assessment session data."""
    assessment_id: str = Field(..., description="Unique assessment ID")
    role: str = Field(..., description="Target role designation")
    department: str = Field(..., description="Department or division")
    learner_context: dict[str, Any] = Field(default_factory=dict, description="Learner context such as experience and baseline competencies")
    blueprint: dict[str, dict[str, int]] = Field(..., description="Assessment question blueprint")
    questions: list[AssessmentQuestion] = Field(..., description="Generated and validated questions")
    created_at: str = Field(..., description="Creation ISO-8601 timestamp")


class AssessmentEvaluateRequest(BaseModel):
    """Request payload for deterministic assessment scoring."""
    model_config = {"extra": "forbid"}

    assessment_id: str = Field(..., description="Unique assessment ID")
    answers: dict[str, int] = Field(
        ...,
        description="Mapping of question_id to learner's chosen option index (0-3)"
    )
    questions: Optional[list[AssessmentQuestion]] = Field(
        default=None,
        description="Optional fallback stored questions when server restarts cleared in-memory cache"
    )


class QuestionResult(BaseModel):
    """Detailed result for an individual evaluated question."""
    question_id: str
    question: Optional[str] = None
    options: list[str] = Field(default_factory=list)
    competency: str
    subcompetency: str
    difficulty: str
    weight: float
    user_answer: Optional[int]
    correct_option: int
    is_correct: bool
    explanation: str


class AssessmentEvaluateResponse(BaseModel):
    """Deterministic assessment scoring result with competency and difficulty breakdown."""
    assessment_id: str
    total_questions: int
    answered_count: int
    unanswered_count: int
    correct_count: int
    incorrect_count: int
    total_score: float
    max_score: float
    accuracy_percent: float
    competency_scores: dict[str, float]
    difficulty_scores: dict[str, float]
    question_results: list[QuestionResult]
