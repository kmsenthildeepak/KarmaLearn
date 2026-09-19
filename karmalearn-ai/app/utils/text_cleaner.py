"""Text cleaning and normalization utilities for official statistical documents."""

import re
import unicodedata


def clean_text(raw_text: str) -> str:
    """Cleans and normalizes extracted text from PDF, PPTX, or DOCX."""
    if not raw_text:
        return ""

    # Normalize unicode (decompose accents, unify special quotes and dashes)
    text = unicodedata.normalize("NFKC", raw_text)

    # Replace common typographic ligatures and unusual whitespace
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\xa0", " ").replace("\u200b", "")

    # Fix broken line hyphenation: e.g. "statis-\ntical" -> "statistical"
    text = re.sub(r"(\b[a-zA-Z]{2,})-\s*\n\s*([a-zA-Z]{2,}\b)", r"\1\2", text)

    # Remove repeated header/footer noise like 'Page X of Y' or 'Page X'
    text = re.sub(r"(?i)\bpage\s+\d+(\s+of\s+\d+)?\b", "", text)

    # Replace multiple hyphens/underscores acting as visual divider lines
    text = re.sub(r"[-_=]{3,}", " ", text)

    # Replace multiple carriage returns / newlines with a single newline or double newline
    text = re.sub(r"\r\n|\r", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Replace consecutive horizontal whitespaces with a single space
    text = re.sub(r"[ \t]+", " ", text)

    # Strip leading and trailing whitespace per line
    lines = [line.strip() for line in text.split("\n")]
    cleaned = "\n".join(line for line in lines if line)

    return cleaned.strip()
