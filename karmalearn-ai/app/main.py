"""KarmaLearn AI - Main FastAPI Microservice Application.

SIH26101 - MoSPI Capacity Building Intelligence Layer.
Provides RESTful APIs for role intelligence, competency gap analysis,
personalized iGOT/TPAC learning paths, document RAG, grounded MCQs, and continuous updates.
"""

import time
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.assessment import router as assessment_router
from app.api.competency import router as competency_router
from app.api.document import router as document_router
from app.api.learning import router as learning_router
from app.api.quiz import router as quiz_router
from app.core.config import settings
from app.core.logging import logger, log_stage
from app.core.security import (
    enforce_production_security,
    verify_internal_service_key_header,
)
from app.services.llm_service import get_llm_provider

enforce_production_security()

app = FastAPI(
    title="KarmaLearn AI Microservice",
    description=(
        "Production AI/ML/NLP intelligence layer for Smart India Hackathon 2026 (SIH26101 - MoSPI). "
        "Provides competency evaluation, gap analysis, iGOT Karmayogi & TPAC resource recommendations, "
        "and document-grounded RAG quiz generation for India's Official Statistical System."
    ),
    version=settings.APP_VERSION,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json"
)

@app.middleware("http")
async def internal_auth_and_logging_middleware(request: Request, call_next):
    """Single central auth layer enforcing X-Internal-Service-Key on every /ai/* route (including future routes)."""
    start_time = time.time()
    path = request.url.path
    if request.method != "OPTIONS" and (path == "/ai" or path.startswith("/ai/")):
        try:
            verify_internal_service_key_header(request.headers.get("X-Internal-Service-Key"))
        except HTTPException as auth_exc:
            duration_ms = (time.time() - start_time) * 1000.0
            logger.warning(
                f"{request.method} {path} -> status={auth_exc.status_code} "
                f"latency={duration_ms:.2f}ms"
            )
            return JSONResponse(status_code=auth_exc.status_code, content={"detail": auth_exc.detail})

    response = await call_next(request)
    duration_ms = (time.time() - start_time) * 1000.0
    logger.info(
        f"{request.method} {path} -> status={response.status_code} "
        f"latency={duration_ms:.2f}ms"
    )
    return response


# Register CORS outermost (after @app.middleware) so preflight OPTIONS and auth errors get proper CORS headers
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


# Register Feature Routers (all /ai/* endpoints are centrally protected by internal_auth_and_logging_middleware)
app.include_router(assessment_router)
app.include_router(competency_router)
app.include_router(learning_router)
app.include_router(document_router)
app.include_router(quiz_router)


@app.get("/", tags=["System"])
def root():
    """Service information index without exposing internal config."""
    provider = get_llm_provider()
    payload = {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "llm_provider": provider.provider_name,
        "health_check": "/health",
        "description": "AI intelligence layer for SIH26101 MoSPI Capacity Building."
    }
    if not settings.is_production:
        payload["documentation"] = "/docs"
    return payload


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
