"""Document intelligence endpoint: /ai/document/analyze."""

import re
import shutil
import uuid
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.core.config import settings
from app.core.logging import logger, log_stage
from app.models.document import DocumentAnalysisResponse
from app.services.orchestrator import orchestrator

router = APIRouter(prefix="/ai/document", tags=["Document Intelligence & RAG"])


@router.post(
    "/analyze",
    response_model=DocumentAnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload and Analyze Statistical Learning Document",
    description=(
        "Accepts PDF, PPTX, or DOCX documents. Extracts text with page/slide preservation, "
        "cleans formatting, performs semantic chunking, identifies domain topics via hybrid NLP, "
        "and indexes embeddings in FAISS for RAG."
    )
)
async def analyze_document(
    file: Optional[UploadFile] = File(None, description="Uploaded PDF, PPTX, or DOCX document file"),
    sample_document_path: Optional[str] = Form(None, description="Path to a server-side sample document for quick API testing")
) -> DocumentAnalysisResponse:
    if file is None and not sample_document_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either an uploaded file or 'sample_document_path' must be provided."
        )

    # Handle direct path testing
    if sample_document_path:
        target_path = Path(sample_document_path)
        if not target_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Sample document path '{sample_document_path}' does not exist on server."
            )
        try:
            return orchestrator.analyze_document(target_path)
        except Exception as e:
            logger.error(f"Failed to analyze document at {target_path}: {e}")
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Document analysis failed: {str(e)}"
            )

    # Handle multipart file upload
    raw_filename = file.filename or "uploaded_document"
    # Prevent path traversal attacks
    if ".." in raw_filename or "/" in raw_filename or "\\" in raw_filename or "\0" in raw_filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Path traversal detected in filename."
        )

    clean_basename = Path(raw_filename).name
    ext = Path(clean_basename).suffix.lower()

    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed extensions: {settings.ALLOWED_EXTENSIONS}"
        )

    # Read and validate file content
    try:
        content = await file.read()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to read uploaded file: {str(e)}"
        )
    finally:
        await file.close()

    if not content or len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Uploaded file '{clean_basename}' is empty (0 bytes)."
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size exceeds maximum allowed limit of {settings.MAX_UPLOAD_SIZE_MB} MB."
        )

    # Generate safe unique filename strictly within UPLOAD_DIR
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    doc_id = f"DOC-{uuid.uuid4().hex[:8].upper()}"
    safe_stem = re.sub(r"[^a-zA-Z0-9_-]", "_", Path(clean_basename).stem)[:30]
    safe_name = f"{doc_id}_{safe_stem}{ext}"
    destination = (settings.UPLOAD_DIR / safe_name).resolve()

    # Path traversal assertion
    upload_dir_resolved = settings.UPLOAD_DIR.resolve()
    try:
        destination.relative_to(upload_dir_resolved)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Path traversal attempt blocked: target destination is outside upload directory."
        )

    try:
        with destination.open("wb") as buffer:
            buffer.write(content)
    except Exception as e:
        logger.error(f"Failed to save uploaded file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to store uploaded file: {str(e)}"
        )

    try:
        return orchestrator.analyze_document(destination, document_id=doc_id)
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(val_err)
        )
    except Exception as e:
        logger.error(f"Processing failed for uploaded document {destination}: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Document parsing failed: {str(e)}"
        )

