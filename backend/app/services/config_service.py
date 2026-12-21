"""
Backend Configuration & Resume Service: Manages candidate profile, search preferences, and resume parsing.
"""
from pathlib import Path
from typing import Dict, Any, Optional
import yaml

from ..core.config import REPO_ROOT, RESUMES_DIR
from ..core.logging import setup_logger
from agent.utils.utils import CONFIG_DIR, load_settings, load_resume
from agent.resume_parser.parser import extract_text_from_file, parse_resume_metadata

logger = setup_logger("config_service")


def get_candidate_settings() -> Dict[str, Any]:
    """Load settings from settings.yaml."""
    return load_settings()


def _sync_experience_from_profile(config: Dict[str, Any]) -> Dict[str, Any]:
    """Derive search & filter experience bounds from candidate.experience_years."""
    cand = config.get("candidate", {}) or {}
    raw_exp = cand.get("experience_years")
    if raw_exp is None or raw_exp == "":
        return config
    try:
        exp_val = max(0, int(round(float(raw_exp))))
    except (TypeError, ValueError):
        return config

    search = config.setdefault("search", {})
    filters = config.setdefault("filters", {})
    search["experience_years"] = exp_val
    filters["experience_min"] = 0
    filters["experience_max"] = exp_val
    filters["include_entry_level_0_to_2"] = True
    return config


def update_candidate_settings(new_config: Dict[str, Any]) -> bool:
    """Save updated settings to settings.yaml, syncing experience bounds from user profile."""
    _sync_experience_from_profile(new_config)
    settings_file = CONFIG_DIR / "settings.yaml"
    with open(settings_file, "w", encoding="utf-8") as f:
        yaml.safe_dump(new_config, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
    logger.info("Candidate settings updated successfully.")
    return True


def get_resume_content() -> str:
    """Load resume plain text."""
    return load_resume()


def update_resume_content(text: str) -> bool:
    """Save resume plain text to storage."""
    resume_targets = [
        RESUMES_DIR / "resume.txt",
        CONFIG_DIR / "resume.txt"
    ]
    for target in resume_targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(text)
    logger.info("Candidate resume plain text updated successfully.")
    return True


def parse_and_save_uploaded_resume(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Parse resume document (PDF, DOCX, TXT), extract text, and update candidate profile."""
    # 1. Extract plain text content from file (validates extension, file size, readability)
    extracted_text = extract_text_from_file(file_bytes=file_bytes, filename=filename)
    if not extracted_text.strip():
        raise ValueError("Could not extract any text from the uploaded document.")

    # 2. Save original file safely to storage/resumes/ (prevent path traversal)
    safe_filename = Path(filename or "resume.txt").name
    if not safe_filename or safe_filename in (".", ".."):
        safe_filename = "uploaded_resume.txt"
    RESUMES_DIR.mkdir(parents=True, exist_ok=True)
    temp_file = RESUMES_DIR / safe_filename
    with open(temp_file, "wb") as f:
        f.write(file_bytes)

    # 3. Parse candidate metadata heuristics (skills, experience, contact)
    metadata = parse_resume_metadata(extracted_text)

    # 4. Automatically save extracted plain text to config/resume.txt and storage/resumes/resume.txt
    update_resume_content(extracted_text)

    # 5. Automatically populate settings.yaml if candidate info detected
    try:
        current_cfg = get_candidate_settings()
        cand = current_cfg.setdefault("candidate", {})
        if metadata.get("name"):
            cand["name"] = metadata["name"]
        if metadata.get("email"):
            cand["email"] = metadata["email"]
        if metadata.get("phone"):
            cand["phone"] = metadata["phone"]
        if metadata.get("experience_years"):
            cand["experience_years"] = metadata["experience_years"]
        if metadata.get("skills"):
            cand["skills"] = metadata["skills"]
        current_cfg["candidate"] = cand
        update_candidate_settings(current_cfg)
    except Exception as e:
        logger.warning(f"Could not auto-sync settings with resume metadata: {e}")

    logger.info(f"Resume '{filename}' parsed successfully. Extracted {len(extracted_text)} characters saved to resume.txt")

    return {
        "success": True,
        "filename": filename,
        "text": extracted_text,
        "content": extracted_text,
        "textLength": len(extracted_text),
        "preview": extracted_text[:400] + "..." if len(extracted_text) > 400 else extracted_text,
        "metadata": metadata
    }

