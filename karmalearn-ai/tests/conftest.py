"""Shared pytest configuration setting isolated test internal service authentication key."""

from app.core.config import settings

TEST_INTERNAL_KEY = "pytest-internal-service-key-0123456789"
settings.KARMALEARN_AI_INTERNAL_KEY = TEST_INTERNAL_KEY
