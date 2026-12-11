"""Internal service authentication, safe document path resolution, upload content checks, and prompt isolation."""

import hmac
from pathlib import Path
from typing import Optional
from urllib.parse import unquote

from fastapi import Header, HTTPException, status

from app.core.config import BASE_DIR, settings


def enforce_production_security() -> None:
    """Fails startup safely when production deployment omits required internal service authentication."""
    if settings.is_production:
        key = (settings.KARMALEARN_AI_INTERNAL_KEY or "").strip()
        if len(key) < 16:
            raise RuntimeError(
                "Production startup aborted: KARMALEARN_AI_INTERNAL_KEY must be set with at least 16 characters."
            )


def verify_internal_service_key_header(provided_key: Optional[str]) -> None:
    """Constant-time verification of the X-Internal-Service-Key shared service secret."""
    expected = (settings.KARMALEARN_AI_INTERNAL_KEY or "").strip()
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Internal AI service authentication is not configured."
        )
    if not provided_key or not provided_key.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing internal service authentication header."
        )
    if not hmac.compare_digest(provided_key.strip().encode("utf-8"), expected.encode("utf-8")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid internal service authentication credentials."
        )


def require_internal_service_key(
    x_internal_service_key: Optional[str] = Header(default=None, alias="X-Internal-Service-Key")
) -> None:
    """FastAPI router dependency enforcing shared-secret backend authentication."""
    verify_internal_service_key_header(x_internal_service_key)


def wrap_untrusted_document_text(text: str) -> str:
    """Isolates untrusted document content from system/task instructions for LLM prompts."""
    sanitized = text.replace("</untrusted_document_content>", "[/untrusted_document_content]")
    return (
        "<untrusted_document_content>\n"
        f"{sanitized}\n"
        "</untrusted_document_content>"
    )


def validate_uploaded_file_content(content: bytes, ext: str) -> None:
    """Performs magic-byte signature validation so mismatched executables/scripts are rejected."""
    ext_low = ext.lower()
    if ext_low == ".pdf":
        if not content.lstrip()[:5].startswith(b"%PDF-"):
            raise ValueError("Invalid PDF file header signature.")
    elif ext_low in (".docx", ".pptx"):
        if not content[:2] == b"PK":
            raise ValueError(f"Invalid OOXML archive signature for {ext_low} file.")
    elif ext_low in (".doc", ".ppt"):
        ole_sig = b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1"
        if not (content.startswith(ole_sig) or content[:2] == b"PK"):
            raise ValueError(f"Invalid Office document signature for {ext_low} file.")


def resolve_safe_sample_document_path(raw_path: str, allow_in_production: bool = False) -> Path:
    """
    Strictly resolves sample/demo document references inside settings.SAMPLE_DOCS_DIR only.
    Blocks production usage when disabled, URL-encoded traversal, '..' segments, absolute paths outside
    SAMPLE_DOCS_DIR, and symbolic link escapes.
    """
    if settings.is_production and not allow_in_production:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Server-side sample_document_path access is disabled in production."
        )

    if not raw_path or not raw_path.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sample document path must not be blank."
        )

    decoded = unquote(raw_path).strip()
    if "\0" in raw_path or "\0" in decoded:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid null byte in sample document path."
        )

    norm_slashes = decoded.replace("\\", "/")
    if ".." in norm_slashes.split("/") or ".." in raw_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Path traversal detected in sample document path."
        )

    sample_dir_resolved = settings.SAMPLE_DOCS_DIR.resolve()
    raw_candidate = Path(norm_slashes)

    if raw_candidate.is_absolute():
        candidate_no_follow = raw_candidate
    elif norm_slashes.startswith("sample_docs/"):
        candidate_no_follow = BASE_DIR / norm_slashes
    else:
        candidate_no_follow = settings.SAMPLE_DOCS_DIR / norm_slashes

    # Reject symlinks anywhere along the path within SAMPLE_DOCS_DIR or on the target itself
    try:
        if candidate_no_follow.is_symlink():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Symbolic links are not permitted for sample documents."
            )
    except OSError:
        pass

    try:
        resolved = candidate_no_follow.resolve()
        resolved.relative_to(sample_dir_resolved)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sample document path must reside inside the approved sample_docs directory."
        )

    # Check intermediate path parts under sample_dir_resolved for symlinks
    rel_parts = resolved.relative_to(sample_dir_resolved).parts
    walk = sample_dir_resolved
    for part in rel_parts:
        walk = walk / part
        if walk.is_symlink():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Symbolic links are not permitted for sample documents."
            )

    if not resolved.exists() or not resolved.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requested sample document not found."
        )

    return resolved
