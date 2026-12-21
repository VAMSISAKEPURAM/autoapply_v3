"""
Backend Job Routes: Job listings, filtering, stats dashboard, status updates, and Excel export.
"""
from fastapi import APIRouter, HTTPException, Query, Response, Depends
from fastapi.responses import FileResponse
from typing import Dict, Any, Optional
from pydantic import BaseModel

from backend.app.api.dependencies.auth_dep import require_authenticated_user
from backend.app.services.job_service import (
    get_jobs_list,
    get_jobs_dashboard_stats,
    update_job_status_record,
    generate_excel_export
)

router = APIRouter(tags=["Jobs Tracker"])


class UpdateJobStatusPayload(BaseModel):
    status: str
    notes: Optional[str] = None


@router.get("/api/jobs")
async def list_jobs_endpoint(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    platform: Optional[str] = None,
    status: Optional[str] = None,
    min_score: Optional[int] = None,
    search: Optional[str] = None,
    user: Dict[str, Any] = Depends(require_authenticated_user)
):
    """Retrieve paginated and filtered jobs from the database."""
    return get_jobs_list(
        page=page,
        page_size=page_size,
        platform=platform,
        status=status,
        min_score=min_score,
        search=search
    )


@router.get("/api/stats")
async def get_stats_endpoint(user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Retrieve summary counts for application tracking cards."""
    return get_jobs_dashboard_stats()


@router.post("/api/jobs/{job_id}/status")
async def update_status_endpoint(
    job_id: int,
    payload: UpdateJobStatusPayload,
    user: Dict[str, Any] = Depends(require_authenticated_user)
):
    """Manually update lifecycle status of a specific job application."""
    success = update_job_status_record(job_id, payload.status, payload.notes)
    if not success:
        raise HTTPException(status_code=404, detail="Job record not found or update failed.")
    return {"success": True, "job_id": job_id, "status": payload.status}


@router.get("/api/jobs/export")
@router.get("/api/export/excel")
async def export_jobs_endpoint(user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Export all tracked jobs into a downloadable styled Excel spreadsheet."""
    try:
        excel_path = generate_excel_export()
        return FileResponse(
            path=str(excel_path),
            filename=excel_path.name,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {e}")

