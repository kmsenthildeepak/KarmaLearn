"""Tests for Document Intelligence, Text Cleaning, and Chunking."""

import pytest
from pathlib import Path
from app.core.config import settings
from app.services.document_service import DocumentService
from app.utils.chunker import chunk_page_or_slide
from app.utils.text_cleaner import clean_text


def test_text_cleaning():
    """Verifies whitespace, quote normalization, and header stripping."""
    raw = "  Chapter 1:  Bar Charts \n\n Page 1 of 10 \n\n\n\n  ‘Data’ is “great”—yes   "
    cleaned = clean_text(raw)
    assert "Page 1 of 10" not in cleaned
    assert "'Data' is \"great\"-yes" in cleaned
    assert "\n\n\n" not in cleaned


def test_chunking_preserves_metadata():
    """Verifies chunker creates chunks with sentence boundary awareness and provenance."""
    sample_text = (
        "Data visualization is essential for official statistics. "
        "Bar charts represent categories with distinct lengths. "
        "Histograms represent continuous variables with adjacent bins. "
        "Scatter plots show bivariate correlation."
    )
    chunks = chunk_page_or_slide(
        text=sample_text,
        document_id="DOC-TEST-01",
        document_name="test.pdf",
        page_or_slide=1,
        chunk_size=120,
        chunk_overlap=30
    )
    assert len(chunks) >= 1
    for c in chunks:
        assert c.document_id == "DOC-TEST-01"
        assert c.document_name == "test.pdf"
        assert c.page_or_slide == 1
        assert len(c.text) > 0


def test_pdf_extraction_and_topics():
    """Verifies end-to-end PDF extraction and hybrid topic detection."""
    pdf_path = settings.SAMPLE_DOCS_DIR / "Introduction_to_Data_Visualization.pdf"
    if not pdf_path.exists():
        pytest.skip("Sample PDF not yet generated.")

    doc_service = DocumentService()
    analysis_res, chunks = doc_service.process_document(pdf_path)

    assert analysis_res.page_or_slide_count == 5
    assert len(chunks) >= 5
    assert "Bar Charts" in analysis_res.topics_detected
    assert "Histograms" in analysis_res.topics_detected
    assert "Scatter Plots" in analysis_res.topics_detected
    assert "Data Visualization" in analysis_res.extracted_competencies
    assert len(analysis_res.competency_mappings) >= 1
    assert analysis_res.competency_mappings[0].competency == "Data Visualization"
    assert 0.40 <= analysis_res.competency_mappings[0].confidence <= 1.0


def test_docx_extraction_and_metadata(tmp_path):
    """Verifies Word document extraction preserves headings, sections, and tables."""
    import docx
    docx_file = tmp_path / "test_doc.docx"
    doc = docx.Document()
    doc.add_heading("Section 1: Survey Sampling Methodologies", level=1)
    doc.add_paragraph("Stratified sampling divides the survey population into homogeneous strata before simple random sampling.")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Stratum"
    table.cell(0, 1).text = "Sample Size"
    table.cell(1, 0).text = "Urban Households"
    table.cell(1, 1).text = "1500"
    doc.save(str(docx_file))

    doc_service = DocumentService()
    analysis, chunks = doc_service.process_document(docx_file)

    assert analysis.page_or_slide_count >= 1
    assert len(chunks) >= 1
    assert any("Stratified" in c.text for c in chunks)
    assert any("Urban Households" in c.text for c in chunks)
    assert any(m.competency in ("Sampling", "Survey Design", "Statistical Analysis") for m in analysis.competency_mappings)


def test_pptx_extraction_and_metadata(tmp_path):
    """Verifies PowerPoint slide extraction preserves slide numbers and shapes."""
    from pptx import Presentation
    from pptx.util import Inches
    pptx_file = tmp_path / "test_pres.pptx"
    prs = Presentation()
    blank_slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(blank_slide_layout)
    txBox = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(4), Inches(2))
    tf = txBox.text_frame
    tf.text = "Chapter 1: Consumer Price Index and Inflation Dynamics"
    p = tf.add_paragraph()
    p.text = "The Consumer Price Index (CPI) measures changes over time in the general level of prices of goods and services."
    prs.save(str(pptx_file))

    doc_service = DocumentService()
    analysis, chunks = doc_service.process_document(pptx_file)

    assert analysis.page_or_slide_count == 1
    assert len(chunks) >= 1
    assert chunks[0].page_or_slide == 1
    assert "Consumer Price Index" in chunks[0].text
    assert any("Price" in m.competency or "Statistical" in m.competency for m in analysis.competency_mappings)


def test_invalid_extension_rejected(tmp_path):
    """Verifies unsupported file extensions are rejected."""
    bad_file = tmp_path / "data.xyz"
    bad_file.write_text("random content", encoding="utf-8")
    doc_service = DocumentService()
    with pytest.raises(ValueError, match="Unsupported file format"):
        doc_service.process_document(bad_file)


def test_empty_document_rejected(tmp_path):
    """Verifies empty 0-byte document is rejected immediately."""
    empty_pdf = tmp_path / "empty.pdf"
    empty_pdf.touch()
    doc_service = DocumentService()
    with pytest.raises(ValueError, match="empty"):
        doc_service.process_document(empty_pdf)


def test_corrupted_file_handling(tmp_path):
    """Verifies corrupted file raises clear error rather than crashing."""
    corrupt_pdf = tmp_path / "corrupt.pdf"
    corrupt_pdf.write_bytes(b"NOT A REAL PDF FILE CONTENT AT ALL")
    doc_service = DocumentService()
    with pytest.raises(ValueError, match="Failed to read PDF|corrupt"):
        doc_service.process_document(corrupt_pdf)


def test_topics_derived_from_actual_content_not_hardcoded(tmp_path):
    """Verifies topics are dynamically extracted from the document and not hardcoded demo values."""
    import docx
    docx_file = tmp_path / "national_accounts.docx"
    doc = docx.Document()
    doc.add_heading("Chapter 1: National Accounts and Gross Value Added Compilation", level=1)
    doc.add_paragraph("Compilation of Gross Domestic Product (GDP) and Gross Value Added (GVA) at basic prices is conducted quarterly.")
    doc.add_paragraph("Deflator derivation uses wholesale price indices and consumer price deflators.")
    doc.save(str(docx_file))

    doc_service = DocumentService()
    analysis, chunks = doc_service.process_document(docx_file)

    detected_topics_lower = [t.lower() for t in analysis.topics_detected]
    # Verify that national accounts / GDP / GVA concepts are detected
    assert any("national accounts" in t or "gross value added" in t or "compilation" in t or "gdp" in t for t in detected_topics_lower)
    # Verify demo-specific hardcoded topics are NOT present
    assert "bar charts" not in detected_topics_lower
    assert "pie charts" not in detected_topics_lower


def test_competency_mapping_avoids_spurious_sampling_or_communication_on_networking_and_unrelated(tmp_path):
    """Networking docs map to Computer Networks without Sampling/Communication leakage; unrelated docs stay empty."""
    import docx

    net_docx = tmp_path / "network_subnet.docx"
    doc = docx.Document()
    doc.add_heading("Unit IV: Transport Layer and Data Communication", level=1)
    doc.add_paragraph("TCP and UDP handle process-to-process communication across IPv4 hosts.")
    doc.add_paragraph("CIDR subnetting splits an IPv4 address size of 32 bits using a subnet mask.")
    doc.save(str(net_docx))

    ds = DocumentService()
    analysis, _ = ds.process_document(net_docx)
    mapped_comps = [m.competency for m in analysis.competency_mappings]
    assert "Computer Networks" in mapped_comps
    assert "Sampling" not in mapped_comps
    assert "Communication" not in mapped_comps

    unrelated_docx = tmp_path / "cooking_recipe.docx"
    doc2 = docx.Document()
    doc2.add_heading("Culinary Baking Guide", level=1)
    doc2.add_paragraph("Preheat the oven and measure flour size evenly before folding the batter.")
    doc2.save(str(unrelated_docx))

    analysis2, _ = ds.process_document(unrelated_docx)
    assert analysis2.competency_mappings == []

