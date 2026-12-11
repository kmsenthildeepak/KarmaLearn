"""Pydantic schemas for Grounded MCQ Quiz generation and evaluation."""

from typing import Any, Optional
from pydantic import BaseModel, Field
from app.models.competency import CompetencyUpdateResponse


class QuizMCQ(BaseModel):
    """Multiple choice question strictly grounded in uploaded learning materials."""
    question_id: str = Field(..., description="Unique question identifier")
    question: str = Field(..., min_length=10, description="Question text")
    options: list[str] = Field(..., min_length=4, max_length=4, description="Four candidate options")
    correct_option: int = Field(..., ge=0, le=3, description="Index of correct option (0-3)")
    difficulty: str = Field("medium", description="Difficulty: easy, medium, hard")
    competency: str = Field(..., description="Framework competency tag")
    topic: str = Field(..., description="Topic extracted from document chunk")
    explanation: str = Field(..., min_length=5, description="Explanation grounded in source material")
    source_chunk_ids: list[str] = Field(..., description="IDs of source document chunks supporting this question")
    page_or_slide: int = Field(..., description="Source page (PDF) or slide (PPTX)")
    source_quote: Optional[str] = Field(None, description="Direct supporting sentence from document")


class QuizGenerateRequest(BaseModel):
    """Request payload for generating grounded MCQs from an indexed document."""
    document_id: str = Field(..., description="ID of previously analyzed document")
    topic: Optional[str] = Field(None, description="Filter or target topic derived from document analysis")
    competency: Optional[str] = Field(None, description="Competency tag derived from document analysis")
    difficulty: Optional[str] = Field("medium", description="Difficulty: easy, medium, hard, or mixed")
    question_count: int = Field(5, ge=1, le=20, description="Number of MCQs to generate")
    excluded_questions: Optional[list[str]] = Field(default_factory=list, description="Question texts to exclude for regeneration diversity")
    learner_id: Optional[str] = Field(None, description="Learner ID for tracking served question history")


class QuizGenerateResponse(BaseModel):
    """Response payload containing generated grounded quiz."""
    quiz_id: str
    document_id: str
    competency: str
    topic: str
    total_questions: int
    questions: list[QuizMCQ]


class QuizEvaluateRequest(BaseModel):
    """Request payload for evaluating learner quiz answers."""
    quiz_id: str = Field(..., description="ID of quiz being answered")
    answers: dict[str, int] = Field(..., description="Mapping of question_id -> chosen option index (0-3)")
    questions: Optional[list[QuizMCQ]] = Field(None, description="Optional quiz questions if not cached on server")
    learner_id: Optional[str] = Field(None, description="Learner ID for competency gain calculation")
    previous_score: Optional[float] = Field(None, description="Current competency score before quiz")


class AIFeedback(BaseModel):
    """Pedagogical feedback generated based solely on performance data."""
    strengths: list[str]
    weaknesses: list[str]
    topics_needing_practice: list[str]
    suggested_next_step: str
    summary: str


class QuizQuestionResult(BaseModel):
    """Detailed evaluation of an individual quiz MCQ."""
    question_id: str
    question: str
    user_answer: Optional[int]
    correct_option: int
    is_correct: bool
    competency: str
    topic: str
    difficulty: str
    explanation: str
    source_chunk_ids: list[str]
    page_or_slide: int


class QuizEvaluateResponse(BaseModel):
    """Deterministic quiz evaluation response with AI feedback."""
    quiz_id: str
    total_questions: int
    correct_count: int
    incorrect_count: int
    score: float
    accuracy_percent: float
    competency_scores: dict[str, float]
    topic_scores: dict[str, float]
    difficulty_scores: dict[str, float]
    feedback: AIFeedback
    question_breakdown: list[QuizQuestionResult]
    competency_update: Optional[CompetencyUpdateResponse] = Field(None, description="Evidence-based competency update")
