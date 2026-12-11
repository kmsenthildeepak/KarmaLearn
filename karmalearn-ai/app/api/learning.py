"""Learning recommendation endpoint: /ai/learning/recommend."""

from fastapi import APIRouter, HTTPException, status
from app.core.logging import logger
from app.models.cycle import (
    ContinuousLearningCycleRequest,
    ContinuousLearningCycleResponse,
)
from app.models.learning import (
    LearningRecommendRequest,
    LearningRecommendResponse,
)
from app.services.orchestrator import orchestrator


router = APIRouter(prefix="/ai/learning", tags=["Learning Recommendations"])


@router.post(
    "/recommend",
    response_model=LearningRecommendResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate Personalized Learning Paths from iGOT & TPAC",
    description=(
        "Executes multi-factor hybrid recommendation scoring (40% gap, 20% role, 15% skill, "
        "10% prereq, 10% history, 5% duration) across unified iGOT and TPAC catalog records."
    )
)
def recommend_learning_paths(request: LearningRecommendRequest) -> LearningRecommendResponse:
    try:
        return orchestrator.generate_learning_path(request)
    except Exception as e:
        logger.error(f"Failed to generate learning recommendations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Learning path recommendation failed due to an internal error."
        )


@router.post(
    "/cycle",
    response_model=ContinuousLearningCycleResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute Complete Continuous Learning Cycle",
    description=(
        "Executes the full end-to-end 12-stage capacity building loop: "
        "Assessment -> Evaluation -> Competency Analysis -> Recommendation -> "
        "Document Analysis -> RAG Retrieval -> Grounded Quiz -> Evaluation -> "
        "AI Feedback -> Competency Update -> Recalculated Gaps -> Updated Recommendation."
    )
)
def run_learning_cycle(
    request: ContinuousLearningCycleRequest
) -> ContinuousLearningCycleResponse:
    try:
        return orchestrator.run_continuous_learning_cycle(request)
    except Exception as e:
        logger.error(f"Failed to execute continuous learning cycle: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Continuous learning cycle execution failed due to an internal error."
        )

