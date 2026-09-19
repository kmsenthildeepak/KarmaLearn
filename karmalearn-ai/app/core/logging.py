"""Structured logging configuration for KarmaLearn AI.

Provides JSON-like or formatted log entries tracking request_id, stage,
latency, and operational metrics without exposing sensitive secrets or credentials.
"""

import logging
import sys
import time
from typing import Any, Optional


class SafeFormatter(logging.Formatter):
    """Custom formatter ensuring secrets are redacted and records have structured fields."""

    REDACTED = "***REDACTED***"
    SENSITIVE_KEYS = ("api_key", "secret", "password", "token", "authorization")

    def format(self, record: logging.LogRecord) -> str:
        # Sanitize attributes
        for key in self.SENSITIVE_KEYS:
            if hasattr(record, key):
                setattr(record, key, self.REDACTED)
        return super().format(record)


def setup_logger(name: str = "karmalearn") -> logging.Logger:
    """Configures and returns the application logger."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler(sys.stdout)
        fmt = (
            "%(asctime)s [%(levelname)s] [%(name)s] "
            "%(message)s"
        )
        formatter = SafeFormatter(fmt=fmt, datefmt="%Y-%m-%d %H:%M:%S")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.propagate = False
    return logger


logger = setup_logger()


def log_stage(
    stage: str,
    action: str,
    details: Optional[dict[str, Any]] = None,
    latency_ms: Optional[float] = None,
    request_id: Optional[str] = None
) -> None:
    """Logs a structured event representing a major pipeline stage."""
    parts = [f"[STAGE: {stage}]", f"action='{action}'"]
    if request_id:
        parts.append(f"request_id='{request_id}'")
    if latency_ms is not None:
        parts.append(f"latency_ms={latency_ms:.2f}")
    if details:
        safe_details = {
            k: ("***REDACTED***" if any(s in k.lower() for s in SafeFormatter.SENSITIVE_KEYS) else v)
            for k, v in details.items()
        }
        parts.append(f"details={safe_details}")
    logger.info(" | ".join(parts))
