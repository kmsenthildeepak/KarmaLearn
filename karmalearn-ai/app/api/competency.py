"""Competency endpoints: /ai/competency/analyze and /ai/competency/update."""

from fastapi import APIRouter, HTTPException, status
from app.core.logging import logger
from app.models.competency import (
    CompetencyAnalyzeRequest,
    CompetencyAnalyzeResponse,
    CompetencyUpdateRequest,
    CompetencyUpdateResponse,
)
from app.services.orchestrator import orchestrator

router = APIRouter(prefix="/ai/competency", tags=["Competency Intelligence"])


@router.post(
    "/analyze",
    response_model=CompetencyAnalyzeResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze Competency Gaps and Priority Tiers",
    description=(
        "Deterministically computes gaps (required - current), assigns categorical priorities "
        "(HIGH for gap>=25, MEDIUM for gap>=10, LOW for gap<10), sorts by urgency, and returns an AI summary."
    )
)
def analyze_competency_gaps(request: CompetencyAnalyzeRequest) -> CompetencyAnalyzeResponse:
    try:
        return orchestrator.run_competency_analysis(request)
    except Exception as e:
        logger.error(f"Failed to analyze competency gaps: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Competency analysis failed due to an internal error."
        )


@router.post(
    "/update",
    response_model=CompetencyUpdateResponse,
    status_code=status.HTTP_200_OK,
    summary="Update Competency from Educational Evidence",
    description=(
        "Applies the bounded, explainable MVP evidence update model: "
        "learning_gain = f(accuracy, difficulty, topic_coverage, question_count, headroom) "
        "to calculate new competency score."
    )
)
def update_competency(request: CompetencyUpdateRequest) -> CompetencyUpdateResponse:
    try:
        return orchestrator.update_competency(request)
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err)
        )
    except Exception as e:
        logger.error(f"Failed to update competency: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Competency update calculation failed."
        )
