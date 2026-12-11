"""Pydantic schemas for the Continuous Capacity Building Orchestration Cycle.

Captures request payloads, stage tracking records, and the comprehensive
top-level ContinuousLearningCycleResponse chaining all 12 intelligence stages.
"""

from typing import Any, Optional
from pydantic import BaseModel, Field

from app.models.assessment import AssessmentEvaluateResponse, AssessmentGenerateResponse
from app.models.competency import CompetencyAnalyzeResponse, CompetencyUpdateResponse
from app.models.document import DocumentAnalysisResponse
from app.models.learning import LearningRecommendResponse
from app.models.quiz import AIFeedback, QuizEvaluateResponse, QuizGenerateResponse


class LearnerProfile(BaseModel):
    """Learner administrative profile and initial competency baseline."""
    learner_id: str = Field("LEARNER-ARUN-001", description="Unique learner identifier")
    name: str = Field("Arun Kumar", description="Learner full name")
    role: str = Field("Statistical Officer", description="Learner cadre/designation")
    department: str = Field("Official Statistics", description="Learner government department")
    experience_years: int = Field(4, description="Years in public administration")
    current_competencies: dict[str, float] = Field(
        default_factory=dict,
        description="Baseline assessed or self-reported competencies"
    )


class RAGRetrievalItem(BaseModel):
    """Retrieved semantic context chunk with provenance and similarity score."""
    chunk_id: str
    page_or_slide: int
    similarity_score: float
    text_snippet: str


class StageExecutionRecord(BaseModel):
    """Execution telemetry and audit record for an individual cycle stage."""
    stage_name: str = Field(..., description="Stage identifier (e.g. ASSESSMENT_GENERATION)")
    execution_type: str = Field(..., description="Classification: AI, DETERMINISTIC, HYBRID, or DEMO")
    status: str = Field("completed", description="Execution status: completed, failed, or skipped")
    started_at: str = Field(..., description="ISO 8601 timestamp when stage began")
    completed_at: str = Field(..., description="ISO 8601 timestamp when stage finished")
    duration_ms: float = Field(..., description="Execution duration in milliseconds")
    details: Optional[dict[str, Any]] = Field(default=None, description="Stage-specific operational metadata")


class ContinuousLearningCycleRequest(BaseModel):
    """Request payload to initiate a continuous learning cycle."""
    learner_id: str = Field("LEARNER-ARUN-001", description="Unique learner identifier")
    learner_name: str = Field("Arun Kumar", description="Full name of the learner")
    role: str = Field("Statistical Officer", description="Learner cadre/designation")
    department: str = Field("Official Statistics", description="Government department")
    experience_years: int = Field(4, ge=0, description="Years in public administration")
    current_competencies: dict[str, float] = Field(
        default_factory=lambda: {
            "Statistical Analysis": 72.0,
            "Data Visualization": 45.0,
            "Python": 38.0,
            "Data Management": 65.0,
            "Communication": 78.0
        },
        description="Baseline assessed or self-reported competencies"
    )
    assessment_question_count: int = Field(10, ge=1, le=20, description="Questions for initial assessment")
    quiz_question_count: int = Field(5, ge=1, le=20, description="Questions for grounded quiz")
    demo_document: Optional[str] = Field(
        "sample_docs/Introduction_to_Data_Visualization.pdf",
        description="Path to learning document for RAG and quiz generation"
    )
    answer_strategy: str = Field(
        "mixed",
        description="Demo answer strategy for assessment: 'mixed' (realistic), 'perfect' (100% correct)"
    )
    quiz_answer_strategy: str = Field(
        "perfect",
        description="Demo answer strategy for quiz: 'perfect' (100% mastery), 'mixed'"
    )


class ContinuousLearningCycleResponse(BaseModel):
    """
    Top-level response payload capturing the entire 12-stage continuous learning lifecycle.
    Chains all inputs, outputs, telemetry, and before/after comparisons into one unified schema.
    """
    cycle_id: str = Field(..., description="Unique cycle execution identifier")
    learner_profile: LearnerProfile
    baseline_competencies: dict[str, float] = Field(
        default_factory=dict,
        description="Initial baseline competencies provided before assessment"
    )
    assessed_competencies: dict[str, float] = Field(
        default_factory=dict,
        description="Competency scores produced by Stage 2 assessment evaluation"
    )
    assessment: Optional[AssessmentGenerateResponse] = None
    assessment_result: Optional[AssessmentEvaluateResponse] = None
    initial_competency_analysis: Optional[CompetencyAnalyzeResponse] = None
    initial_learning_path: Optional[LearningRecommendResponse] = None
    selected_document: Optional[str] = None
    document_analysis: Optional[DocumentAnalysisResponse] = None
    rag_retrieval: Optional[list[RAGRetrievalItem]] = None
    quiz: Optional[QuizGenerateResponse] = None
    quiz_result: Optional[QuizEvaluateResponse] = None
    ai_feedback: Optional[AIFeedback] = None
    competency_update: Optional[CompetencyUpdateResponse] = None
    updated_competency_profile: Optional[dict[str, float]] = None
    final_competency_analysis: Optional[CompetencyAnalyzeResponse] = None
    updated_learning_path: Optional[LearningRecommendResponse] = None
    cycle_summary: str = Field("", description="Executive summary of cycle progression and gains")
    cycle_status: str = Field("completed", description="Overall cycle status: completed, failed, or partial")
    stage_records: list[StageExecutionRecord] = Field(default_factory=list, description="Stage-by-stage execution trace")
    timings: dict[str, float] = Field(default_factory=dict, description="Stage duration map in milliseconds")
    orchestration_metadata: Optional[dict[str, Any]] = Field(None, description="Execution mode, provider, and telemetry provenance metadata")
    failed_stage: Optional[str] = Field(None, description="Name of stage that failed, if any")
    error_message: Optional[str] = Field(None, description="Error message on failure")
