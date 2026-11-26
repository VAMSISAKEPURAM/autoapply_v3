"""
Job Service
Handles job querying, pagination, dashboard stats, status updates, and Excel export.
"""
from typing import Dict, Any, List, Optional
from pathlib import Path
from backend.app.database.db import (
    get_db_connection,
    get_summary_stats,
    update_job_status
)
from agent.tools.exporter import export_jobs_to_excel


def get_jobs_list(
    page: int = 1,
    page_size: int = 20,
    platform: Optional[str] = None,
    status: Optional[str] = None,
    min_score: Optional[int] = None,
    search: Optional[str] = None,
    sort_by: str = "id",
    order: str = "desc"
) -> Dict[str, Any]:
    """Query jobs with filtering, pagination, and sorting."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        query = "SELECT * FROM jobs WHERE 1=1"
        count_query = "SELECT COUNT(*) FROM jobs WHERE 1=1"
        params: List[Any] = []

        if status and status.lower() != "all":
            query += " AND status = ?"
            count_query += " AND status = ?"
            params.append(status)

        if platform and platform.lower() != "all":
            query += " AND platform = ?"
            count_query += " AND platform = ?"
            params.append(platform)

        if search:
            query += " AND (title LIKE ? OR company LIKE ? OR location LIKE ?)"
            count_query += " AND (title LIKE ? OR company LIKE ? OR location LIKE ?)"
            term = f"%{search}%"
            params.extend([term, term, term])

        if min_score is not None:
            query += " AND relevance_score >= ?"
            count_query += " AND relevance_score >= ?"
            params.append(min_score)

        cursor.execute(count_query, params)
        total_records = cursor.fetchone()[0]

        allowed_sort = {"id", "created_at", "relevance_score", "title", "company", "status", "applied_at"}
        if sort_by not in allowed_sort:
            sort_by = "id"
        order_dir = "DESC" if order.lower() == "desc" else "ASC"

        query += f" ORDER BY {sort_by} {order_dir} LIMIT ? OFFSET ?"
        offset = (page - 1) * page_size
        query_params = list(params) + [page_size, offset]

        cursor.execute(query, query_params)
        rows = cursor.fetchall()
        jobs = [dict(row) for row in rows]

        total_pages = max(1, (total_records + page_size - 1) // page_size)
        return {
            "jobs": jobs,
            "total": total_records,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages
        }


def get_jobs_dashboard_stats() -> Dict[str, Any]:
    """Retrieve aggregate counts across all application stages."""
    return get_summary_stats()


def update_job_status_record(job_id: int, status: str, notes: Optional[str] = None) -> bool:
    """Update job status in database."""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM jobs WHERE id = ?", (job_id,))
            if not cursor.fetchone():
                return False
        update_job_status(job_id=job_id, status=status, error_message=notes)
        return True
    except Exception:
        return False


def generate_excel_export() -> Path:
    """Generate Excel workbook of all tracked job records."""
    return export_jobs_to_excel()
