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
            query += " AND LOWER(status) = LOWER(?)"
            count_query += " AND LOWER(status) = LOWER(?)"
            params.append(status)

        if platform and platform.lower() != "all":
            query += " AND LOWER(platform) = LOWER(?)"
            count_query += " AND LOWER(platform) = LOWER(?)"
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


def _scan_all_excel_and_db_cumulative() -> Dict[str, Any]:
    """
    Aggregate unique jobs across all historical Excel reports in agent/reports/
    plus the live SQLite jobs table (deduplicated by Job URL).
    """
    import openpyxl
    from agent.tools.exporter import REPORTS_DIR

    unique_jobs: Dict[str, Dict[str, Any]] = {}
    files_scanned = 0

    def _merge_record(key: str, status: str, score: Optional[int] = None):
        st = (status or "scraped").strip().lower()
        existing = unique_jobs.get(key)
        if not existing:
            unique_jobs[key] = {"status": st, "score": score}
        else:
            # Preserve 'applied' if any record was applied
            if st == "applied" or existing["status"] == "applied":
                existing["status"] = "applied"
            elif st in ("qualified", "scored") and existing["status"] == "scraped":
                existing["status"] = st
            if score is not None:
                existing["score"] = score

    if REPORTS_DIR.exists():
        for xlsx in sorted(REPORTS_DIR.glob("*.xlsx")):
            if xlsx.name.startswith("~$"):
                continue
            try:
                wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
                ws = wb.active
                rows_iter = ws.iter_rows(values_only=True)
                header = next(rows_iter, None)
                if not header:
                    wb.close()
                    continue
                files_scanned += 1
                col_map = {str(h).strip().lower(): idx for idx, h in enumerate(header) if h is not None}
                url_idx = col_map.get("job url", col_map.get("url", 5))
                st_idx = col_map.get("status", 6)
                site_idx = col_map.get("site", col_map.get("platform", 1))
                comp_idx = col_map.get("company", 2)
                title_idx = col_map.get("job title", col_map.get("title", 3))
                score_idx = col_map.get("fit score", col_map.get("score"))

                for row in rows_iter:
                    if not row:
                        continue
                    url_val = str(row[url_idx]).strip() if url_idx is not None and url_idx < len(row) and row[url_idx] else ""
                    if not url_val:
                        site_v = str(row[site_idx] or "") if site_idx < len(row) else ""
                        comp_v = str(row[comp_idx] or "") if comp_idx < len(row) else ""
                        title_v = str(row[title_idx] or "") if title_idx < len(row) else ""
                        if not (comp_v or title_v):
                            continue
                        url_val = f"{site_v}|{comp_v}|{title_v}".lower()
                    st_val = str(row[st_idx]) if st_idx is not None and st_idx < len(row) and row[st_idx] else "scraped"
                    sc_val = None
                    if score_idx is not None and score_idx < len(row) and isinstance(row[score_idx], (int, float)):
                        sc_val = int(row[score_idx])
                    _merge_record(url_val, st_val, sc_val)
                wb.close()
            except Exception:
                continue

    # Merge live SQLite DB rows (always up-to-date for current & future cycles)
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT url, platform, company, title, status, relevance_score FROM jobs")
        for r in cur.fetchall():
            key = (r["url"] or f"{r['platform']}|{r['company']}|{r['title']}").strip()
            _merge_record(key, r["status"], r["relevance_score"])

    total_unique = len(unique_jobs)
    applied_unique = sum(1 for v in unique_jobs.values() if v["status"] == "applied")
    scores = [v["score"] for v in unique_jobs.values() if isinstance(v["score"], int)]
    qualified_unique = sum(1 for s in scores if s >= 75)
    avg_score_unique = round(sum(scores) / len(scores)) if scores else None

    return {
        "cumulative_total": total_unique,
        "cumulative_applied": applied_unique,
        "cumulative_qualified": qualified_unique,
        "cumulative_scored": len(scores),
        "cumulative_avg_score": avg_score_unique,
        "excel_files_scanned": files_scanned,
    }


def get_jobs_dashboard_stats() -> Dict[str, Any]:
    """Retrieve both Last-Cycle (live DB) and Cumulative (All Excel + DB) KPIs."""
    last_cycle = get_summary_stats()
    cumulative = _scan_all_excel_and_db_cumulative()
    return {
        **last_cycle,
        "last_cycle_total": last_cycle.get("total", 0),
        "last_cycle_applied": last_cycle.get("applied_count", 0),
        "last_cycle_qualified": last_cycle.get("qualified_count", 0),
        "last_cycle_scored": last_cycle.get("scored_count", 0),
        "last_cycle_avg_score": last_cycle.get("avg_score"),
        **cumulative,
    }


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
