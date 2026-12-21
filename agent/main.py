"""
AI Job Application Agent - Main Autonomous Engine & CLI
Provides full pipeline automation: Job Discovery -> Groq LLM Ranking -> Browser Application.
"""
import sys
import os
import argparse
from pathlib import Path
from typing import Optional, List

# Ensure UTF-8 stdout/stderr on Windows consoles/redirects to prevent cp1252 UnicodeEncodeError
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

# Ensure repository root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from rich.console import Console
from rich.table import Table
from playwright.sync_api import sync_playwright

from agent.utils import load_settings, load_resume, setup_logger
from agent.platforms import get_enabled_platforms, get_all_registered_platforms, print_platform_status_table
from agent.job_discovery.scraper import scrape_all_platforms
from agent.resume_matching.ranker import run_ranker
from agent.tools.exporter import export_jobs_to_excel
from agent.tools.license import activate_license_key, validate_license_key
from agent.workflows.scheduler import start_scheduler_daemon, start_background_scheduler
from agent.memory.store import memory
from backend.app.database.db import (
    init_db,
    get_summary_stats,
    get_jobs_for_application
)

console = Console(legacy_windows=False)
logger = setup_logger("agent.cli")


def check_user_session():
    """Verify local active user session and display user status."""
    try:
        from backend.app.services.auth_service import get_active_user_session
        session = get_active_user_session()
        if session:
            console.print(f"[bold green]✔ Active Account: {session.get('email')} | Plan: {session.get('plan', 'free').upper()}[/bold green]")
            return session
        else:
            console.print("[dim yellow]Notice: First-time user setup available at http://127.0.0.1:8000/landing[/dim yellow]")
            return None
    except Exception:
        return None


def show_banner():
    console.print(
        "[bold cyan]┌─────────────────────────────────────────────────────────────────┐[/bold cyan]\n"
        "[bold cyan]│[/bold cyan] [bold white]AI Job Application Agent - Autonomous Engine v2.0               [/bold white][bold cyan]│[/bold cyan]\n"
        "[bold cyan]│[/bold cyan] [dim]Stealth Playwright Automation • Groq LLM • Multi-Platform Adapters[/dim] [bold cyan]│[/bold cyan]\n"
        "[bold cyan]└─────────────────────────────────────────────────────────────────┘[/bold cyan]"
    )
    check_user_session()


def cmd_scrape(sites: Optional[List[str]] = None):
    """Execute multi-platform job discovery and scraping."""
    console.print("\n[bold cyan]=== [1/3] Multi-Platform Job Discovery ===[/bold cyan]")
    memory.start_run("scrape")
    init_db()
    settings = load_settings()
    platforms = get_enabled_platforms(settings, requested_sites=sites)
    results = scrape_all_platforms(settings, platforms=platforms)
    total_found = sum(int(s.get("found", 0)) for s in results.values() if isinstance(s, dict))
    total_new = sum(int(s.get("new", 0)) for s in results.values() if isinstance(s, dict))
    memory.update_step("scrape_completed", jobs_discovered=total_new)
    for p_name, p_stats in results.items():
        if isinstance(p_stats, dict):
            if p_stats.get("error"):
                console.print(f"[yellow]  • {p_name.capitalize()}: error={p_stats['error']}[/yellow]")
            else:
                console.print(
                    f"[cyan]  • {p_name.capitalize()}: {p_stats.get('found', 0)} evaluated, "
                    f"{p_stats.get('new', 0)} new saved, {p_stats.get('filtered', 0)} filtered[/cyan]"
                )
    console.print(f"[bold green]Discovered {total_new} new candidate jobs ({total_found} total evaluated) across {len(results)} platform(s).[/bold green]")


def cmd_rank(sites: Optional[List[str]] = None):
    """Execute Groq LLM semantic relevance scoring."""
    console.print("\n[bold cyan]=== [2/3] Groq LLM Semantic Scoring ===[/bold cyan]")
    memory.start_run("rank")
    init_db()
    if sites:
        for s in sites:
            console.print(f"[cyan]Scoring jobs for platform: {s}...[/cyan]")
            stats = run_ranker(platform=s)
            console.print(f"[green]Scored {stats.get('processed', 0)} jobs ({stats.get('qualified', 0)} qualified).[/green]")
    else:
        stats = run_ranker()
        console.print(f"[green]Scored {stats.get('processed', 0)} jobs ({stats.get('qualified', 0)} qualified).[/green]")
    memory.update_step("rank_completed", jobs_scored=stats.get("processed", 0))


def cmd_apply(sites: Optional[List[str]] = None, dry_run: Optional[bool] = None):
    """Execute stealth browser application workflow."""
    console.print("\n[bold cyan]=== [3/3] Autonomous Application Pipeline ===[/bold cyan]")
    memory.start_run("apply")
    init_db()
    settings = load_settings()
    if dry_run is not None:
        settings.setdefault("execution", {})["dry_run"] = dry_run

    headless = settings.get("execution", {}).get("headless", False)
    is_dry_run = settings.get("execution", {}).get("dry_run", False)
    platforms = get_enabled_platforms(settings, requested_sites=sites)
    min_score = settings.get("filters", {}).get("min_relevance_score", 75)
    max_apps = settings.get("filters", {}).get("max_applications_per_run", 20)

    if not platforms:
        console.print("[yellow]No active platform adapters enabled.[/yellow]")
        return

    from agent.application.applier import _check_cloud_or_local_quota, _consume_cloud_or_local_quota, _is_active_user_pro
    is_pro = _is_active_user_pro()
    if is_pro:
        max_apps = max(max_apps, 1000)
    if not is_dry_run and not is_pro and not _check_cloud_or_local_quota():
        console.print("[bold yellow]Free tier 24-hour quota (10 applications) reached. Next applications will resume automatically after the 24-hour window resets, or upgrade to Pro for unlimited.[/bold yellow]")
        memory.update_step("apply_skipped_quota", jobs_applied=0)
        memory.finish_run()
        return

    resume_text = load_resume()
    applied_count = 0

    console.print(f"[bold green]✔ Starting Autonomous Apply Engine: Processing {len(platforms)} platform(s) one-by-one (visible browser)...[/bold green]")

    with sync_playwright() as p:
        for idx, platform in enumerate(platforms, start=1):
            console.print(f"\n[bold cyan]=== [{idx}/{len(platforms)}] Platform: {platform.display_name} ===[/bold cyan]")
            eligible_jobs = get_jobs_for_application(min_score=min_score, limit=max_apps, platform=platform.name)
            if not eligible_jobs:
                console.print(f"[dim]No unapplied jobs with score >= {min_score} on {platform.display_name}. Moving to next platform.[/dim]")
                continue

            console.print(f"[bold green]Found {len(eligible_jobs)} qualified job(s) for {platform.display_name}. Opening browser...[/bold green]")

            try:
                browser, context = platform.get_authenticated_context(p, headless=headless)
                if not browser or not context:
                    console.print(f"[yellow]Session required for {platform.display_name}. Please connect on Tab 2 (Connect Platforms).[/yellow]")
                    continue

                page = context.new_page()
                stats = {"applied": 0, "failed": 0, "skipped": 0, "already_applied": 0, "external redirect": 0}
                try:
                    quota_exhausted = False
                    for j_idx, job in enumerate(eligible_jobs, start=1):
                        if not is_dry_run and not is_pro and not _check_cloud_or_local_quota():
                            console.print("[bold yellow]  ! Free tier 24-hour quota (10 applications) reached. Stopping apply loop.[/bold yellow]")
                            quota_exhausted = True
                            break
                        console.print(f"[cyan]  -> Applying [{j_idx}/{len(eligible_jobs)}]: '{job.get('title')}' at '{job.get('company')}' (Score: {job.get('relevance_score')})...[/cyan]")
                        result = platform.apply(page, job, settings, resume_text)
                        if result in stats:
                            stats[result] += 1
                        else:
                            stats[result] = 1
                        if result == "applied":
                            applied_count += 1
                            if not is_dry_run:
                                _consume_cloud_or_local_quota(platform.name, job.get("id"))
                            console.print(f"[bold green]     ✓ Applied successfully to '{job.get('title')}' at '{job.get('company')}'![/bold green]")
                        elif result == "external redirect":
                            console.print(f"[dim yellow]     ➜ Marked as external company redirect.[/dim yellow]")
                        elif result == "already applied":
                            console.print(f"[dim]     ℹ Already applied previously.[/dim]")
                        else:
                            console.print(f"[yellow]     Status: {result}[/yellow]")
                    console.print(f"[bold green]Completed {platform.display_name} applications: {stats}[/bold green]")
                finally:
                    browser.close()
                if quota_exhausted:
                    break
            except Exception as e:
                logger.error(f"Application error on {platform.name}: {e}", exc_info=True)
                console.print(f"[red]Error applying on {platform.display_name}: {e}[/red]")

    memory.update_step("apply_completed", jobs_applied=applied_count)
    memory.finish_run()


def cmd_run_all(sites: Optional[List[str]] = None, dry_run: Optional[bool] = None):
    """Execute full end-to-end pipeline: Scrape -> Rank -> Apply."""
    show_banner()
    console.print("\n[bold magenta]Starting Full Autonomous Agent Cycle...[/bold magenta]")
    cmd_scrape(sites=sites)
    cmd_rank(sites=sites)
    cmd_apply(sites=sites, dry_run=dry_run)
    console.print("\n[bold green]Full Cycle Complete! Updating Excel report...[/bold green]")
    cmd_export()
    cmd_summary()


def cmd_login(sites: Optional[List[str]] = None):
    """Launch visible browser for interactive manual platform login."""
    show_banner()
    settings = load_settings()
    platforms = get_enabled_platforms(settings, requested_sites=sites)
    if not platforms:
        console.print("[yellow]No platforms selected for login.[/yellow]")
        return

    with sync_playwright() as p:
        for platform in platforms:
            console.print(f"\n[bold cyan]Launching interactive login for {platform.display_name}...[/bold cyan]")
            success = platform.login_interactive(p, headless=False)
            if success:
                console.print(f"[bold green]Session for {platform.display_name} successfully saved![/bold green]")
            else:
                console.print(f"[yellow]Login not completed for {platform.display_name}.[/yellow]")


def cmd_summary():
    """Display tracked application counts in a rich table."""
    init_db()
    stats = get_summary_stats()
    table = Table(title="Multi-Platform Agent Status Summary", header_style="bold cyan")
    table.add_column("Status Lifecycle", style="bold")
    table.add_column("Count", justify="right", style="green")

    for status, count in stats.items():
        if status != "total":
            table.add_row(status.capitalize(), str(count))

    table.add_section()
    table.add_row("Total Jobs Tracked", str(stats.get("total", 0)), style="bold yellow")
    console.print(table)


def cmd_export():
    """Export all applications to Excel report."""
    filepath = export_jobs_to_excel()
    console.print(f"[green]Report exported to: {filepath}[/green]")


def cmd_schedule():
    """Run autonomous scheduling daemon."""
    show_banner()
    console.print("[bold cyan]Starting Autonomous Background Scheduler Daemon...[/bold cyan]")
    start_scheduler_daemon(launch_ui=False, block=True)


def main():
    parser = argparse.ArgumentParser(description="AI Job Application Agent")
    parser.add_argument(
        "action",
        nargs="?",
        default="run",
        choices=["run", "scrape", "rank", "apply", "login", "summary", "export", "schedule", "init"],
        help="Command to execute (default: run)"
    )
    parser.add_argument("--sites", type=str, default=None, help="Comma-separated platform list (naukri,linkedin,indeed,etc.)")
    parser.add_argument("--dry-run", action="store_true", help="Preview mode without submitting live applications")

    args = parser.parse_args()
    sites_list = [s.strip().lower() for s in args.sites.split(",")] if args.sites else None

    if args.action == "run":
        cmd_run_all(sites=sites_list, dry_run=args.dry_run)
    elif args.action == "scrape":
        cmd_scrape(sites=sites_list)
    elif args.action == "rank":
        cmd_rank(sites=sites_list)
    elif args.action == "apply":
        cmd_apply(sites=sites_list, dry_run=args.dry_run)
    elif args.action == "login":
        cmd_login(sites=sites_list)
    elif args.action == "summary":
        cmd_summary()
    elif args.action == "export":
        cmd_export()
    elif args.action == "schedule":
        cmd_schedule()
    elif args.action == "init":
        init_db()
        console.print("[green]Database initialized successfully.[/green]")


if __name__ == "__main__":
    main()

