"""Assessment endpoints: /ai/assessment/generate, /ai/assessment/evaluate, and /ai/assessment/{assessment_id}."""

from fastapi import APIRouter, HTTPException, status
from app.core.logging import logger
from app.models.assessment import (
    AssessmentEvaluateRequest,
    AssessmentEvaluateResponse,
    AssessmentGenerateRequest,
    AssessmentGenerateResponse,
    StoredAssessment,
)
from app.services.orchestrator import orchestrator

router = APIRouter(prefix="/ai/assessment", tags=["Assessment Intelligence"])


@router.post(
    "/generate",
    response_model=AssessmentGenerateResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate Role-Based Competency Assessment",
    description=(
        "Produces a deterministic question blueprint based on current vs required competencies, "
        "generates strictly tagged questions aligned with the MoSPI framework, and stores the session."
    )
)
def generate_assessment(request: AssessmentGenerateRequest) -> AssessmentGenerateResponse:
    try:
        return orchestrator.generate_assessment(request)
    except Exception as e:
        logger.error(f"Failed to generate assessment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Assessment generation failed due to an internal error."
        )


@router.get(
    "/{assessment_id}",
    response_model=StoredAssessment,
    status_code=status.HTTP_200_OK,
    summary="Retrieve Stored Assessment Session",
    description="Retrieves a stored assessment session by ID including blueprint, questions, and metadata."
)
def get_assessment(assessment_id: str) -> StoredAssessment:
    stored = orchestrator.get_assessment(assessment_id)
    if not stored:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Assessment '{assessment_id}' not found."
        )
    return stored


@router.post(
    "/evaluate",
    response_model=AssessmentEvaluateResponse,
    status_code=status.HTTP_200_OK,
    summary="Deterministically Evaluate Assessment Answers",
    description=(
        "Scores learner responses strictly using deterministic arithmetic against stored assessment questions. "
        "Calculates total score, accuracy %, competency-wise breakdown %, and difficulty-wise metrics."
    )
)
def evaluate_assessment(request: AssessmentEvaluateRequest) -> AssessmentEvaluateResponse:
    stored = orchestrator.get_assessment(request.assessment_id)
    active_questions = stored.questions if stored else request.questions
    if not active_questions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Assessment '{request.assessment_id}' not found."
        )
    try:
        return orchestrator.evaluate_assessment(request, questions=active_questions)
    except ValueError as val_err:
        logger.warning(f"Validation error during evaluation: {val_err}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err)
        )
    except Exception as e:
        logger.error(f"Failed to evaluate assessment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Assessment evaluation failed due to an internal error."
        )
