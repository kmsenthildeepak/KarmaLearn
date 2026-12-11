"""KarmaLearn AI - Main FastAPI Microservice Application.

SIH26101 - MoSPI Capacity Building Intelligence Layer.
Provides RESTful APIs for role intelligence, competency gap analysis,
personalized iGOT/TPAC learning paths, document RAG, grounded MCQs, and continuous updates.
"""

import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.assessment import router as assessment_router
from app.api.competency import router as competency_router
from app.api.document import router as document_router
from app.api.learning import router as learning_router
from app.api.quiz import router as quiz_router
from app.core.config import settings
from app.core.logging import logger, log_stage
from app.services.llm_service import get_llm_provider

app = FastAPI(
    title="KarmaLearn AI Microservice",
    description=(
        "Production AI/ML/NLP intelligence layer for Smart India Hackathon 2026 (SIH26101 - MoSPI). "
        "Provides competency evaluation, gap analysis, iGOT Karmayogi & TPAC resource recommendations, "
        "and document-grounded RAG quiz generation for India's Official Statistical System."
    ),
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS configuration allowing Spring Boot backend and React frontend without wildcard+credentials
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware logging request latency and HTTP status codes."""
    start_time = time.time()
    response = await call_next(request)
    duration_ms = (time.time() - start_time) * 1000.0
    logger.info(
        f"{request.method} {request.url.path} -> status={response.status_code} "
        f"latency={duration_ms:.2f}ms"
    )
    return response


# Register Feature Routers
app.include_router(assessment_router)
app.include_router(competency_router)
app.include_router(learning_router)
app.include_router(document_router)
app.include_router(quiz_router)


@app.get("/", tags=["System"])
def root():
    """Service information and API documentation index."""
    provider = get_llm_provider()
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "llm_provider": provider.provider_name,
        "documentation": "/docs",
        "health_check": "/health",
        "description": "AI intelligence layer for SIH26101 MoSPI Capacity Building."
    }


@app.get("/health", tags=["System"])
def health():
    """
    Health check endpoint reporting active LLM provider and embedding configuration.
    Returns status, service name, active llm_provider, and embedding_provider without exposing secrets.
    """
    provider = get_llm_provider()
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "llm_provider": provider.provider_name,
        "embedding_provider": settings.EMBEDDING_PROVIDER
    }
