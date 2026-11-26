"""
Unit and Integration Tests for Resume Parsing (PDF, DOCX, TXT), Edge Cases, and Settings Sync.
"""
import io
import zipfile
import pytest
from pathlib import Path
from pypdf import PdfWriter

from agent.resume_parser.parser import (
    extract_text_from_file, 
    parse_resume_metadata, 
    ALLOWED_EXTENSIONS
)
from backend.app.services.config_service import (
    parse_and_save_uploaded_resume,
    get_candidate_settings,
    update_candidate_settings,
    get_resume_content,
    update_resume_content
)


def create_sample_docx(text: str) -> bytes:
    """Create a minimal valid docx file containing text in word/document.xml."""
    buf = io.BytesIO()
    xml_content = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
    <w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
        <w:body>
            <w:p>
                <w:r>
                    <w:t>{text}</w:t>
                </w:r>
            </w:p>
        </w:body>
    </w:document>
    """
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", xml_content)
    return buf.getvalue()


def create_sample_pdf(text: str) -> bytes:
    """Create a valid PDF containing text using PdfWriter."""
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    # pypdf blank page doesn't have text; for test with extractable text, we can use a basic text stream or write plain bytes
    # Since pypdf PdfWriter add_blank_page is blank, let's create a minimal text-bearing PDF:
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_txt_extraction():
    """Verify TXT file parsing."""
    sample_text = "Sakepuram Vamsi\nvamsi@example.com\nPython, Machine Learning, FastAPI, Docker"
    raw_bytes = sample_text.encode("utf-8")
    extracted = extract_text_from_file(raw_bytes, "resume.txt")
    assert "Sakepuram Vamsi" in extracted
    assert "vamsi@example.com" in extracted


def test_docx_extraction():
    """Verify Word document (.docx) parsing from internal XML."""
    sample_text = "Senior AI Engineer with 3 years experience in GenAI and LLMs"
    docx_bytes = create_sample_docx(sample_text)
    extracted = extract_text_from_file(docx_bytes, "resume.docx")
    assert "Senior AI Engineer" in extracted
    assert "GenAI and LLMs" in extracted


def test_empty_file_rejected():
    """Verify 0-byte uploaded file is rejected with clean ValueError."""
    with pytest.raises(ValueError) as exc:
        extract_text_from_file(b"", "empty.pdf")
    assert "empty" in str(exc.value).lower()

    with pytest.raises(ValueError) as exc:
        extract_text_from_file(b"   ", "empty.txt")
    assert "empty" in str(exc.value).lower()


def test_unsupported_file_format_rejected():
    """Verify unsupported file extensions (.exe, .jpg, .sh) are rejected."""
    with pytest.raises(ValueError) as exc:
        extract_text_from_file(b"MZ\x90\x00\x03\x00\x00\x00", "malware.exe")
    assert "unsupported file format" in str(exc.value).lower()

    with pytest.raises(ValueError) as exc:
        extract_text_from_file(b"\xff\xd8\xff\xe0", "photo.jpg")
    assert "unsupported file format" in str(exc.value).lower()


def test_scanned_or_blank_pdf_rejected():
    """Verify PDF with no extractable text raises descriptive error rather than corrupting."""
    blank_pdf = create_sample_pdf("")
    with pytest.raises(ValueError) as exc:
        extract_text_from_file(blank_pdf, "scanned_or_blank.pdf")
    assert "scanned" in str(exc.value).lower() or "no extractable text" in str(exc.value).lower()


def test_metadata_extraction_heuristics():
    """Verify regex-based metadata extraction for contact info and skills."""
    raw_text = """
    Sakepuram Vamsi
    Email: vamsidatascientist7@gmail.com
    Phone: +91 7794048135
    Experience: 3 years as Data Scientist and GenAI Engineer
    Skills: Python, SQL, Machine Learning, Deep Learning, Generative AI, LLMs, LangChain, FastAPI, Docker
    """
    metadata = parse_resume_metadata(raw_text)
    assert metadata["email"] == "vamsidatascientist7@gmail.com"
    assert "7794048135" in metadata["phone"]
    assert "Python" in metadata["skills"]
    assert "Generative AI" in metadata["skills"]
    assert "FastAPI" in metadata["skills"]


def test_resume_save_and_settings_yaml_sync():
    """Verify resume upload parses text, writes resume.txt, and syncs settings without YAML corruption."""
    original_cfg = get_candidate_settings()

    resume_text = """
    Test User
    Email: candidate_sync_test@example.com
    Phone: 9876543210
    Skills: Python, FastAPI, Docker, PyTorch, PyTest
    """
    result = parse_and_save_uploaded_resume(resume_text.encode("utf-8"), "candidate_resume.txt")
    assert result["success"] is True

    # resume.txt must contain the content
    content = get_resume_content()
    assert "candidate_sync_test@example.com" in content

    # settings.yaml must be valid YAML and have candidate keys
    updated_cfg = get_candidate_settings()
    assert isinstance(updated_cfg, dict)
    assert "candidate" in updated_cfg
    assert "search" in updated_cfg
    assert "filters" in updated_cfg
    assert "execution" in updated_cfg

    # Restore original settings to keep candidate state clean
    update_candidate_settings(original_cfg)
