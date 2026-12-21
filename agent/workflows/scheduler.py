import time
import threading
import schedule
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from rich.console import Console
from rich.panel import Panel

from .utils import load_settings, setup_logger
from .db import init_db, get_summary_stats
from .exporter import export_jobs_to_excel

logger = setup_logger("scheduler")
console = Console()

# Global Master Agent Scheduler State Tracker
scheduler_state: Dict[str, Any] = {
    "is_running": False,
    "interval_hours": 1,
    "current_cycle_status": "idle",  # "idle", "scraping", "ranking", "applying", "exporting"
    "last_cycle_start": None,
    "last_cycle_end": None,
    "next_cycle_time": None,
    "total_cycles_completed": 0,
    "last_error": None,
    "worker_thread": None,
    "stop_event": None
}

_scheduler_lock = threading.Lock()


def get_scheduler_status() -> Dict[str, Any]:
    """Retrieve thread-safe snapshot of Master Agent Scheduler status."""
    with _scheduler_lock:
        return {
            "isRunning": scheduler_state["is_running"],
            "intervalHours": scheduler_state["interval_hours"],
            "currentCycleStatus": scheduler_state["current_cycle_status"],
            "lastCycleStart": scheduler_state["last_cycle_start"],
            "lastCycleEnd": scheduler_state["last_cycle_end"],
            "nextCycleTime": scheduler_state["next_cycle_time"],
            "totalCyclesCompleted": scheduler_state["total_cycles_completed"],
            "lastError": scheduler_state["last_error"]
        }


def run_hourly_job_cycle():
    """
    Execute one full automated multi-platform cycle:
    1. Scrape latest listings across all configured platforms (Naukri, LinkedIn, Foundit, Indeed, Shine, Instahyre)
    2. Score & rank against resume with Groq LLM
    3. Apply to qualified jobs across enabled platforms (hands-free)
    4. Export updated Excel report
    """
    init_db()
    settings = load_settings()
    dry_run = settings.get("execution", {}).get("dry_run", False)
    
    from .db import can_user_run_agent, record_agent_run_start, record_agent_run_finish, get_user_entitlement
    from agent.application.applier import _resolve_active_user_id
    active_uid = _resolve_active_user_id()
    entitlement = get_user_entitlement(user_id=active_uid)
    is_pro = bool(entitlement.get("isPro", False) or entitlement.get("isUnlimited", False))
    effective_interval = 1

    run_id = None
    if not dry_run and not is_pro:
        can_run, reason, plan_info = can_user_run_agent(user_id=active_uid)
        if not can_run:
            console.print(Panel(
                f"[bold yellow]Master Agent: Execution Deferred[/bold yellow]\n\n"
                f"{reason}\n\n"
                f"[bold cyan]Upgrade to Pro to remove the 10 jobs / 24h limit and apply to unlimited jobs![/bold cyan]",
                title="Plan Quota Restriction",
                border_style="yellow"
            ))
            with _scheduler_lock:
                scheduler_state["current_cycle_status"] = "idle"
                scheduler_state["next_cycle_time"] = plan_info.get("next_reset_time")
                scheduler_state["interval_hours"] = 1
            return

    if not dry_run:
        run_id = record_agent_run_start(user_id=active_uid, plan_id="pro" if is_pro else "free", action="scheduler")

    interval_hours = effective_interval
    
    cycle_start = datetime.now()
    with _scheduler_lock:
        scheduler_state["last_cycle_start"] = cycle_start.strftime("%Y-%m-%d %H:%M:%S")
        scheduler_state["current_cycle_status"] = "starting"
        scheduler_state["interval_hours"] = effective_interval
        scheduler_state["last_error"] = None

    console.print(Panel(
        f"[bold cyan]Master Agent: Starting Multi-Platform Hourly Cycle ({'Pro Unlimited' if is_pro else 'Free: 10/24h'})[/bold cyan]\n"
        f"[white]Timestamp: {cycle_start.strftime('%Y-%m-%d %H:%M:%S')}[/white]\n"
        f"[white]Configured Platforms: {settings.get('sites', ['naukri'])}[/white]",
        border_style="cyan"
    ))

    try:
        from agent.main import cmd_scrape, cmd_rank, cmd_apply

        # 1. Scrape across enabled platforms
        with _scheduler_lock:
            scheduler_state["current_cycle_status"] = "scraping"
        console.print("\n[bold cyan]Phase 1/4: Scraping Latest Job Postings Across Platforms...[/bold cyan]")
        cmd_scrape()

        # 2. Rank with Groq LLM
        with _scheduler_lock:
            scheduler_state["current_cycle_status"] = "ranking"
        console.print("\n[bold cyan]Phase 2/4: Groq LLM Fit Scoring & Filtering...[/bold cyan]")
        cmd_rank()

        # 3. Apply to Qualified Jobs across enabled platforms
        with _scheduler_lock:
            scheduler_state["current_cycle_status"] = "applying"
        console.print("\n[bold cyan]Phase 3/4: Applying to Qualified Jobs...[/bold cyan]")
        cmd_apply(dry_run=dry_run)

        # 4. Generate & Save Excel Report
        with _scheduler_lock:
            scheduler_state["current_cycle_status"] = "exporting"
        console.print("\n[bold cyan]Phase 4/4: Exporting Excel Report...[/bold cyan]")
        excel_path = export_jobs_to_excel()

        summary = get_summary_stats()
        cycle_end = datetime.now()
        next_time = cycle_end + timedelta(hours=interval_hours)

        if run_id:
            ent = get_user_entitlement(active_uid)
            record_agent_run_finish(run_id, status="completed", jobs_applied=ent.get("usedToday", 0))

        with _scheduler_lock:
            scheduler_state["current_cycle_status"] = "idle"
            scheduler_state["last_cycle_end"] = cycle_end.strftime("%Y-%m-%d %H:%M:%S")
            scheduler_state["next_cycle_time"] = next_time.strftime("%Y-%m-%d %H:%M:%S")
            scheduler_state["total_cycles_completed"] += 1

        console.print(Panel(
            f"[bold green]Master Agent: Cycle Completed Successfully![/bold green]\n\n"
            f"• Plan Tier: {'Pro (Hourly Unlimited)' if is_pro else 'Free (Hourly, 10 jobs / 24h)'}\n"
            f"• Excel Report: [underline green]{excel_path}[/underline green]\n"
            f"• Total Tracked in DB: {summary.get('total', 0)}\n"
            f"• Next Scheduled Cycle: {next_time.strftime('%Y-%m-%d %H:%M:%S')}",
            title="Master Agent Cycle Summary",
            border_style="green"
        ))

    except Exception as e:
        logger.error(f"Error occurred during automated cycle: {e}", exc_info=True)
        if run_id:
            record_agent_run_finish(run_id, status="error", error_message=str(e))
        with _scheduler_lock:
            scheduler_state["current_cycle_status"] = "error"
            scheduler_state["last_error"] = str(e)
        console.print(f"[bold red]Cycle encountered an error: {e}. Will retry in next schedule.[/bold red]")


def start_background_scheduler(interval_hours: Optional[int] = None) -> bool:
    """
    Start continuous scheduler in background thread.
    Runs every 1 hour (interval_hours = 1) for both Free and Pro plans.
    """
    init_db()
    if interval_hours is None:
        interval_hours = 1

    with _scheduler_lock:
        if scheduler_state["is_running"]:
            return False

        stop_event = threading.Event()
        scheduler_state["is_running"] = True
        scheduler_state["interval_hours"] = interval_hours
        scheduler_state["stop_event"] = stop_event

    def _loop():
        # Clear any old schedule jobs
        schedule.clear()
        
        # Immediate first cycle
        run_hourly_job_cycle()
        schedule.every(interval_hours).hours.do(run_hourly_job_cycle)

        while not stop_event.is_set():
            schedule.run_pending()
            time.sleep(5)

        schedule.clear()
        with _scheduler_lock:
            scheduler_state["is_running"] = False
            scheduler_state["current_cycle_status"] = "idle"
            scheduler_state["next_cycle_time"] = None

    thread = threading.Thread(target=_loop, daemon=True, name="MasterSchedulerDaemon")
    with _scheduler_lock:
        scheduler_state["worker_thread"] = thread
    thread.start()
    return True


def stop_background_scheduler() -> bool:
    """Signal background scheduler thread to gracefully stop."""
    with _scheduler_lock:
        if not scheduler_state["is_running"]:
            return False
        
        event = scheduler_state.get("stop_event")
        if event:
            event.set()
        scheduler_state["is_running"] = False
        scheduler_state["current_cycle_status"] = "idle"
        scheduler_state["next_cycle_time"] = None
    return True


def trigger_cycle_now() -> bool:
    """Manually trigger one cycle in background thread."""
    with _scheduler_lock:
        if scheduler_state["current_cycle_status"] not in ("idle", "error", None):
            return False  # Already in an active cycle

    threading.Thread(target=run_hourly_job_cycle, daemon=True).start()
    return True


def start_scheduler_daemon(
    interval_hours: int = 1, 
    with_ui: bool = True, 
    host: str = "127.0.0.1", 
    port: int = 8000
):
    """
    Run continuous master scheduler daemon, optionally serving the Web UI alongside it.
    """
    init_db()
    settings = load_settings()
    sites = settings.get("sites", ["naukri", "linkedin", "foundit", "indeed", "shine", "instahyre"])
    
    if with_ui:
        import uvicorn
        import webbrowser

        console.print(Panel.fit(
            f"[bold magenta]Master Autonomous Job Search & Apply Agent (with Web Dashboard)[/bold magenta]\n"
            f"[white]• Platforms: {', '.join(sites)}[/white]\n"
            f"[white]• Continuous Daemon: Every {interval_hours} Hour(s)[/white]\n"
            f"[white]• Web UI Dashboard: http://{host}:{port}[/white]\n"
            f"[white]• Excel Output: reports/applied_jobs_latest.xlsx[/white]",
            border_style="magenta"
        ))

        # Launch Web UI Server in a background daemon thread
        def _run_server():
            config = uvicorn.Config("src.web.app:app", host=host, port=port, log_level="warning")
            server = uvicorn.Server(config)
            server.run()

        server_thread = threading.Thread(target=_run_server, daemon=True, name="WebUIServer")
        server_thread.start()

        # Open Web Browser
        def _open_browser():
            time.sleep(1.2)
            try:
                webbrowser.open(f"http://{host}:{port}")
            except Exception:
                pass

        threading.Thread(target=_open_browser, daemon=True).start()
    else:
        console.print(Panel.fit(
            f"[bold green]Multi-Platform 24/7 Automated Job Apply Daemon[/bold green]\n"
            f"[white]• Active Platforms: {', '.join(sites)}[/white]\n"
            f"[white]• Interval: Every {interval_hours} Hour(s)[/white]\n"
            f"[white]• Real-time Excel Export: reports/applied_jobs_latest.xlsx[/white]",
            border_style="green"
        ))

    # Run immediate first cycle on launch
    console.print("\n[yellow]Executing initial multi-platform job cycle now...[/yellow]")
    with _scheduler_lock:
        scheduler_state["is_running"] = True
        scheduler_state["interval_hours"] = interval_hours

    schedule.clear()
    run_hourly_job_cycle()
    schedule.every(interval_hours).hours.do(run_hourly_job_cycle)

    console.print(f"\n[cyan]Master Agent daemon is running. Next cycle in {interval_hours} hour(s). Press Ctrl+C to stop.[/cyan]\n")

    while True:
        try:
            schedule.run_pending()
            time.sleep(10)
        except KeyboardInterrupt:
            console.print("\n[yellow]Master Agent stopped by user.[/yellow]")
            with _scheduler_lock:
                scheduler_state["is_running"] = False
                scheduler_state["current_cycle_status"] = "idle"
            break
        except Exception as e:
            logger.error(f"Scheduler loop exception: {e}")
            time.sleep(30)
