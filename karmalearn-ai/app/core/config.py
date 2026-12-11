"""Application configuration using Pydantic Settings."""

import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    """KarmaLearn AI microservice application settings."""
    model_config = SettingsConfigDict(
        env_file=os.path.join(BASE_DIR, ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_NAME: str = "KarmaLearn AI"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # LLM Provider Configuration
    # Options: "mock" (deterministic offline), "gemini", "openai", "real"
    LLM_PROVIDER: str = "mock"

    # OpenAI / OpenAI-compatible API
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"

    # Google Gemini API
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-1.5-flash"

    # LLM operational parameters
    LLM_TIMEOUT_SECONDS: float = 45.0
    LLM_MAX_RETRIES: int = 3
    LLM_FALLBACK_TO_MOCK: bool = False

    # Embedding Provider ("local" or "real")
    EMBEDDING_PROVIDER: str = "local"

    # Storage paths
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    VECTOR_STORE_DIR: Path = BASE_DIR / "vector_store"
    SAMPLE_DOCS_DIR: Path = BASE_DIR / "sample_docs"

    # Data files
    FRAMEWORK_FILE: Path = BASE_DIR / "app" / "data" / "competency_framework.json"
    ROLES_FILE: Path = BASE_DIR / "app" / "data" / "roles.json"
    RESOURCES_FILE: Path = BASE_DIR / "app" / "data" / "learning_resources.json"

    # Security & limits
    MAX_UPLOAD_SIZE_MB: int = 25
    ALLOWED_EXTENSIONS: tuple[str, ...] = (".pdf", ".pptx", ".ppt", ".docx", ".doc")
    KARMALEARN_AI_INTERNAL_KEY: Optional[str] = None
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8081",
        "http://127.0.0.1:8081",
        "https://karma-learn.vercel.app",
        "https://karmalearn-1.onrender.com",
    ]

    @property
    def is_production(self) -> bool:
        return (
            self.APP_ENV.strip().lower() == "production"
            or os.getenv("RENDER", "").strip().lower() == "true"
        )

settings = Settings()

# Ensure directories exist
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.VECTOR_STORE_DIR.mkdir(parents=True, exist_ok=True)
settings.SAMPLE_DOCS_DIR.mkdir(parents=True, exist_ok=True)
