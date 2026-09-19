"""Semantic and boundary-aware chunking for documents."""

import re
from typing import Optional
from app.models.document import DocumentChunk


def split_into_sentences(text: str) -> list[str]:
    """Splits a body of text into individual sentences using regex punctuation patterns."""
    # Split on periods/exclamations/question marks followed by whitespace or end of string
    sentence_pattern = r"(?<=[.?!])\s+(?=[A-Z0-9\(\[\"\'])"
    raw_sentences = re.split(sentence_pattern, text)
    sentences = [s.strip() for s in raw_sentences if s.strip()]
    return sentences if sentences else [text]


def chunk_page_or_slide(
    text: str,
    document_id: str,
    document_name: str,
    page_or_slide: int,
    chunk_size: int = 650,
    chunk_overlap: int = 120,
    start_chunk_idx: int = 1
) -> list[DocumentChunk]:
    """Chunks text from a single page/slide, respecting sentence boundaries and assigning metadata."""
    if not text or len(text.strip()) < 20:
        return []

    sentences = split_into_sentences(text)
    chunks: list[DocumentChunk] = []
    current_sentences: list[str] = []
    current_length = 0
    chunk_counter = start_chunk_idx

    for sentence in sentences:
        sentence_len = len(sentence)
        if current_length + sentence_len > chunk_size and current_sentences:
            chunk_content = " ".join(current_sentences).strip()
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{document_id}-CH{chunk_counter:02d}",
                    document_id=document_id,
                    document_name=document_name,
                    page_or_slide=page_or_slide,
                    text=chunk_content,
                    topics=[],
                    char_count=len(chunk_content)
                )
            )
            chunk_counter += 1

            # Retain overlap sentences
            overlap_sentences: list[str] = []
            overlap_len = 0
            for s in reversed(current_sentences):
                if overlap_len + len(s) <= chunk_overlap:
                    overlap_sentences.insert(0, s)
                    overlap_len += len(s)
                else:
                    break
            current_sentences = overlap_sentences
            current_length = sum(len(s) for s in current_sentences)

        current_sentences.append(sentence)
        current_length += sentence_len

    if current_sentences:
        final_content = " ".join(current_sentences).strip()
        if len(final_content) >= 20:
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{document_id}-CH{chunk_counter:02d}",
                    document_id=document_id,
                    document_name=document_name,
                    page_or_slide=page_or_slide,
                    text=final_content,
                    topics=[],
                    char_count=len(final_content)
                )
            )

    return chunks
