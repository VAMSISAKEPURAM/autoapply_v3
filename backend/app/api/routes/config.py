"""
Backend Config & Resume Routes: Candidate profile settings, keywords, locations, and resume uploads.
"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from typing import Dict, Any

from backend.app.api.dependencies.auth_dep import require_authenticated_user
from backend.app.services.config_service import (
    get_candidate_settings,
    update_candidate_settings,
    get_resume_content,
    update_resume_content,
    parse_and_save_uploaded_resume
)

router = APIRouter(tags=["Configuration & Resume"])


@router.get("/api/config")
async def get_config_endpoint(user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Retrieve candidate search preferences from settings.yaml."""
    return get_candidate_settings()


@router.post("/api/config")
async def update_config_endpoint(payload: Dict[str, Any], user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Save candidate search preferences to settings.yaml."""
    update_candidate_settings(payload)
    return {"success": True, "message": "Settings updated successfully."}


@router.get("/api/resume")
async def get_resume_endpoint(user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Retrieve candidate plain text resume and extracted metadata."""
    content = get_resume_content()
    from agent.resume_parser.parser import parse_resume_metadata
    metadata = parse_resume_metadata(content) if content else {}
    return {
        "success": True,
        "content": content,
        "text": content,
        "metadata": metadata
    }


@router.post("/api/resume")
async def update_resume_endpoint(payload: Dict[str, str], user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Update candidate plain text resume directly."""
    content = payload.get("content", "")
    update_resume_content(content)
    return {"success": True, "message": "Resume text saved successfully."}


@router.post("/api/resume/upload")
async def upload_resume_file_endpoint(file: UploadFile = File(...), user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Upload and parse candidate resume file (PDF, DOCX, TXT)."""
    file_bytes = await file.read()
    try:
        return parse_and_save_uploaded_resume(file_bytes=file_bytes, filename=file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse resume: {e}")


