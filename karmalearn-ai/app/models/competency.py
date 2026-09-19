"""Pydantic schemas for Competency analysis, gap detection, and evidence-based updates."""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class PriorityLevel(str, Enum):
    """Categorical gap priority level."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class CompetencyGapItem(BaseModel):
    """Calculated gap and priority for a specific competency."""
    competency: str
    current_score: float
    required_score: float
    gap: float
    priority: PriorityLevel
    role_importance: float = 1.0


class CompetencyAnalyzeRequest(BaseModel):
    """Request payload for competency gap analysis."""
    role: Optional[str] = Field("Statistical Officer", description="Learner cadre or designation")
    current_scores: dict[str, float] = Field(
        ...,
        description="Learner's current assessed competency scores (0-100)"
    )
    required_scores: Optional[dict[str, float]] = Field(
        None,
        description="Optional required benchmarks. If omitted, fetched from roles.json framework"
    )


class CompetencyAnalyzeResponse(BaseModel):
    """Deterministic gap analysis response with priority ranking and AI summary."""
    role: str
    is_demo_threshold: bool = True
    disclaimer: str
    gaps: list[CompetencyGapItem]
    priority_summary: dict[PriorityLevel, list[str]]
    ai_summary: str


class CompetencyUpdateRequest(BaseModel):
    """Request payload for updating competency following learning/quiz activity."""
    learner_id: Optional[str] = Field("LEARNER-ARUN-001", description="Learner unique identifier")
    competency: str = Field(..., description="Name of competency to update")
    previous_score: float = Field(..., ge=0, le=100, description="Baseline competency score (0-100)")
    quiz_accuracy: float = Field(..., ge=0, le=100, description="Accuracy percentage achieved (0-100)")
    question_difficulty: str = Field("medium", description="Difficulty level of completed material/quiz")
    topic_coverage: float = Field(1.0, ge=0.0, le=1.0, description="Proportion of subtopics mastered (0.0 - 1.0)")
    question_count: int = Field(5, ge=1, description="Number of questions answered")
    learning_activity: Optional[str] = Field(
        "RAG Quiz on uploaded learning material",
        description="Type of learning evidence provided"
    )


class CompetencyUpdateResponse(BaseModel):
    """Calculated evidence-based competency update response."""
    competency: str
    previous_score: float
    learning_gain: float
    new_score: float
    model_name: str = "MVP evidence-based competency update model"
    gain_breakdown: dict[str, float]
    explanation: str
