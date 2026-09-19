"""Pydantic schemas for Document Intelligence, Text Chunks, and Topic Extraction."""

from pydantic import BaseModel, Field


class DocumentChunk(BaseModel):
    """Structured text chunk extracted from uploaded learning materials with provenance metadata."""
    chunk_id: str = Field(..., description="Unique chunk ID, e.g. DOC1-CH01")
    document_id: str = Field(..., description="Unique document ID")
    document_name: str = Field(..., description="Original filename")
    page_or_slide: int = Field(..., description="Page number (PDF/DOCX) or slide number (PPTX)")
    text: str = Field(..., min_length=10, description="Cleaned textual content of chunk")
    topics: list[str] = Field(default_factory=list, description="Key topics detected in this chunk")
    char_count: int = Field(..., description="Character count of chunk")


class CompetencyMapping(BaseModel):
    """Mapping of document content to an official MoSPI competency with confidence."""
    competency: str = Field(..., description="Official framework competency name")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score from 0.0 to 1.0")


class DocumentAnalysisResponse(BaseModel):
    """Response returned upon completing document parsing, chunking, topic detection, and embedding."""
    document_id: str
    filename: str
    file_type: str
    page_or_slide_count: int
    total_chunks: int
    topics_detected: list[str]
    extracted_competencies: list[str]
    competency_mappings: list[CompetencyMapping] = Field(default_factory=list)
    sample_chunks: list[DocumentChunk]
    message: str

