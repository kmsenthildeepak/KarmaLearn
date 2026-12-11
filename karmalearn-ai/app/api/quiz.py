"""Quiz endpoints: /ai/quiz/generate and /ai/quiz/evaluate."""

from fastapi import APIRouter, HTTPException, status
from app.core.logging import logger
from app.models.quiz import (
    QuizEvaluateRequest,
    QuizEvaluateResponse,
    QuizGenerateRequest,
    QuizGenerateResponse,
    QuizMCQ,
)
from app.services.orchestrator import orchestrator

router = APIRouter(prefix="/ai/quiz", tags=["Quiz Generation & Evaluation"])

# In-memory session cache for generated quizzes: quiz_id -> list[QuizMCQ]
_QUIZ_CACHE: dict[str, list[QuizMCQ]] = {}


@router.post(
    "/generate",
    response_model=QuizGenerateResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate Grounded Quiz MCQs via RAG",
    description=(
        "Retrieves relevant semantic chunks from an indexed document using FAISS vector search, "
        "and prompts the LLM to formulate strictly grounded MCQs with chunk citations and page numbers."
    )
)
def generate_quiz(request: QuizGenerateRequest) -> QuizGenerateResponse:
    try:
        response = orchestrator.generate_quiz(request)
        _QUIZ_CACHE[response.quiz_id] = response.questions
        return response
    except ValueError as val_err:
        msg = str(val_err)
        low = msg.lower()
        if "no indexed content" in low or "not found" in low:
            code = status.HTTP_404_NOT_FOUND
        elif "insufficient grounded material" in low:
            code = status.HTTP_422_UNPROCESSABLE_ENTITY
        else:
            code = status.HTTP_400_BAD_REQUEST
        raise HTTPException(
            status_code=code,
            detail=msg
        )
    except Exception as e:
        logger.error(f"Quiz generation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate quiz due to an internal error."
        )


@router.post(
    "/evaluate",
    response_model=QuizEvaluateResponse,
    status_code=status.HTTP_200_OK,
    summary="Deterministically Evaluate Quiz and Generate AI Feedback",
    description=(
        "Scores quiz answers deterministically (accuracy %, topic breakdown, difficulty breakdown) "
        "and produces qualitative AI pedagogical feedback highlighting strengths, weaknesses, and next steps."
    )
)
def evaluate_quiz(request: QuizEvaluateRequest) -> QuizEvaluateResponse:
    cached_questions = _QUIZ_CACHE.get(request.quiz_id)
    if not request.questions and not cached_questions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"Quiz '{request.quiz_id}' not found in server session cache. "
                f"Please pass the 'questions' array directly in the payload."
            )
        )
    try:
        return orchestrator.evaluate_quiz(request, cached_questions=cached_questions)
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err)
        )
    except Exception as e:
        logger.error(f"Quiz evaluation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Quiz evaluation failed due to invalid request data."
        )
