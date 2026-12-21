import re
import urllib.parse
from typing import List, Dict, Any, Optional
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .utils import load_settings, normalize_job_url, random_delay, setup_logger
from .db import upsert_job
from .filters import build_naukri_search_url, filter_job_card, is_experience_matching, is_location_matching

logger = setup_logger("scraper")


def construct_search_url(keyword: str, location: str = "", experience_years: int = 1, job_age_days: int = 30) -> str:
    """
    Construct resilient Naukri search URL with experience, city, and freshness filters.
    """
    return build_naukri_search_url(
        keyword=keyword, 
        location=location, 
        experience_years=experience_years, 
        job_age_days=job_age_days
    )


def scroll_page_smoothly(page: Page):
    """Smooth human-like scrolling to trigger lazy loaded job tuples."""
    try:
        page.evaluate("""
            window.scrollBy({
                top: window.innerHeight * 0.7,
                behavior: 'smooth'
            });
        """)
        random_delay(0.8, 1.5)
        page.evaluate("""
            window.scrollBy({
                top: window.innerHeight * 0.7,
                behavior: 'smooth'
            });
        """)
        random_delay(0.8, 1.5)
    except Exception as e:
        logger.debug(f"Scroll step notice: {e}")


def extract_job_card(card) -> Dict[str, Any]:
    """Extract structured details from a single Naukri job card element."""
    job = {
        "title": "",
        "url": "",
        "company": "",
        "location": "",
        "experience": "",
        "skills": "",
        "posted_date": "",
        "apply_type": "unknown",
        "description": ""
    }

    try:
        # Title & URL
        title_el = card.locator("a.title, .title a, a[class*='title']").first
        if title_el.count() > 0:
            job["title"] = title_el.inner_text().strip()
            raw_url = title_el.get_attribute("href") or ""
            job["url"] = normalize_job_url(raw_url)

        # Company
        comp_el = card.locator("a.comp-name, .comp-name, a[class*='comp-name'], .companyInfo a").first
        if comp_el.count() > 0:
            job["company"] = comp_el.inner_text().strip()

        # Experience
        exp_el = card.locator(".exp-wrap, .exp, .experience, [class*='exp-wrap']").first
        if exp_el.count() > 0:
            job["experience"] = exp_el.inner_text().strip()

        # Location
        loc_el = card.locator(".loc-wrap, .locWdth, .location, [class*='loc-wrap']").first
        if loc_el.count() > 0:
            job["location"] = loc_el.inner_text().strip()

        # Description / Snippet
        desc_el = card.locator(".job-desc, .job-description, .desc, [class*='job-desc']").first
        if desc_el.count() > 0:
            job["description"] = desc_el.inner_text().strip()

        # Skills Tags
        skill_els = card.locator(".tags-list li, .tag-li, .dots-wrapper li, [class*='tag-li']").all()
        skills = [el.inner_text().strip() for el in skill_els if el.inner_text().strip()]
        job["skills"] = ", ".join(skills)

        # Posted date
        date_el = card.locator(".date, .posted-by, [class*='job-post-day'], [class*='date']").first
        if date_el.count() > 0:
            job["posted_date"] = date_el.inner_text().strip()

    except Exception as e:
        logger.debug(f"Error parsing partial card info: {e}")

    return job


def scrape_search_results(
    page: Page, 
    keyword: str, 
    location: str, 
    settings: Dict[str, Any], 
    max_pages: int = 2
) -> Dict[str, int]:
    """
    Search and scrape jobs across pages for a specific keyword and location with full filtering.
    """
    search_cfg = settings.get("search", {})
    filters_cfg = settings.get("filters", {})
    strict_exp = filters_cfg.get("strict_experience_match", False)
    profile_exp = search_cfg.get("experience_years") or settings.get("candidate", {}).get("experience_years")
    exp_years = int(round(float(profile_exp))) if (strict_exp and profile_exp is not None) else None
    job_age_days = filters_cfg.get("max_job_age_days", 30)

    url = construct_search_url(
        keyword=keyword, 
        location=location, 
        experience_years=exp_years, 
        job_age_days=job_age_days
    )
    logger.info(f"[Naukri] Navigating to filtered search URL: {url}")
    
    total_found = 0
    total_new = 0
    total_filtered = 0
    total_existing = 0
    
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=45000)
    except Exception as e:
        logger.error(f"[Naukri] Failed to load search page: {e}")
        return {"found": 0, "new": 0, "filtered": 0, "existing": 0}

    card_selectors = [
        ".srp-jobtuple-wrapper",
        ".cust-job-tuple",
        "article.jobTuple",
        "div[data-job-id]",
        ".jobTuple"
    ]
    combined_sel = ", ".join(card_selectors)

    for current_page in range(1, max_pages + 1):
        logger.info(f"[Naukri] Scraping page {current_page}/{max_pages} for '{keyword}' in '{location}' (Exp: {exp_years} Yrs)...")

        # Wait for Naukri SPA job cards instead of relying only on a fixed sleep
        try:
            page.wait_for_selector(combined_sel, timeout=10000)
        except Exception:
            pass
        random_delay(2.0, 3.5)
        scroll_page_smoothly(page)

        cards = []
        for selector in card_selectors:
            matched = page.locator(selector).all()
            if matched:
                cards = matched
                logger.info(f"[Naukri] Found {len(cards)} job listings using selector '{selector}'")
                break

        if not cards:
            try:
                page_title = page.title()
            except Exception:
                page_title = "Unknown"
            logger.warning(f"[Naukri] No job cards found on page {current_page} (title='{page_title}', url='{page.url}').")
            break

        page_new = 0
        page_filtered = 0
        page_existing = 0
        for card in cards:
            job_info = extract_job_card(card)
            if not (job_info.get("url") and job_info.get("title")):
                continue

            total_found += 1
            job_info["platform"] = "naukri"

            # Apply Experience, City & Role Filters
            passed, reason = filter_job_card(job_info, settings)
            if not passed:
                page_filtered += 1
                total_filtered += 1
                logger.info(f"[Naukri Filter] ✗ Discarded: '{job_info['title']}' at '{job_info['company']}' (Reason: {reason})")
                continue

            # If passed, store in database
            is_new = upsert_job(job_info)
            if is_new:
                page_new += 1
                total_new += 1
                logger.info(f"[Naukri Filter] ✓ Saved: '{job_info['title']}' | {job_info['company']} | {job_info['location']} | Exp: {job_info['experience']}")
            else:
                page_existing += 1
                total_existing += 1

        logger.info(
            f"[Naukri] Page {current_page} complete: {len(cards)} cards seen, "
            f"{page_new} newly saved, {page_existing} already tracked, {page_filtered} discarded by filters."
        )

        # Check for next page (click Next, with direct page URL fallback)
        if current_page < max_pages:
            advanced = False
            try:
                next_button = page.locator("a.styles_btn__f8Vaq:has-text('Next'), a:has-text('Next'), .pagination a:has-text('Next')").first
                if next_button.count() > 0 and next_button.is_visible(timeout=2500):
                    logger.info("[Naukri] Clicking Next page button...")
                    next_button.click()
                    random_delay(2.5, 4.0)
                    advanced = True
            except Exception as e:
                logger.info(f"[Naukri] Next button click failed: {e}")

            if not advanced:
                try:
                    parsed = urllib.parse.urlparse(url)
                    next_path = re.sub(r"-\d+$", "", parsed.path.rstrip("/")) + f"-{current_page + 1}"
                    next_url = urllib.parse.urlunparse((parsed.scheme, parsed.netloc, next_path, "", parsed.query, ""))
                    logger.info(f"[Naukri] Navigating directly to page {current_page + 1}: {next_url}")
                    page.goto(next_url, wait_until="domcontentloaded", timeout=35000)
                    random_delay(2.0, 3.5)
                    advanced = True
                except Exception as e:
                    logger.info(f"[Naukri] Pagination fallback stopped: {e}")
                    break

    return {"found": total_found, "new": total_new, "filtered": total_filtered, "existing": total_existing}


def run_scraper(page: Page, settings: Dict[str, Any]) -> Dict[str, int]:
    """Execute full search across all configured keywords and locations."""
    search_cfg = settings.get("search", {})
    keywords = search_cfg.get("keywords", ["Python Developer"])
    locations = search_cfg.get("locations", [""])
    max_pages = settings.get("filters", {}).get("max_pages_per_run", 2)

    total_stats = {"found": 0, "new": 0, "filtered": 0}
    
    for kw in keywords:
        for loc in locations:
            logger.info(f"\n--- Searching: Keyword='{kw}', Location='{loc}' ---")
            stats = scrape_search_results(page, keyword=kw, location=loc, settings=settings, max_pages=max_pages)
            total_stats["found"] += stats["found"]
            total_stats["new"] += stats["new"]
            total_stats["filtered"] += stats.get("filtered", 0)
            random_delay(4.0, 7.0)

    logger.info(
        f"\n[Naukri] Scraping Run Summary: {total_stats['found']} listings evaluated, "
        f"{total_stats['new']} new qualified jobs stored, {total_stats['filtered']} filtered out."
    )
    return total_stats


def scrape_all_platforms(settings: Dict[str, Any], platforms: Optional[List[Any]] = None) -> Dict[str, Dict[str, int]]:
    """Execute multi-platform scraping coordinator across all enabled platform adapters."""
    from playwright.sync_api import sync_playwright
    headless = settings.get("execution", {}).get("headless", False)
    all_stats = {}

    if not platforms:
        from .platforms import get_enabled_platforms
        platforms = get_enabled_platforms(settings)

    with sync_playwright() as p:
        for platform in platforms:
            try:
                browser, context = platform.get_authenticated_context(p, headless=headless)
                if not browser or not context:
                    all_stats[platform.name] = {"found": 0, "new": 0, "error": "auth_required"}
                    continue
                page = context.new_page()
                try:
                    stats = platform.search_jobs(page, settings)
                    all_stats[platform.name] = stats
                finally:
                    browser.close()
            except Exception as e:
                logger.error(f"Error scraping platform {platform.name}: {e}", exc_info=True)
                all_stats[platform.name] = {"found": 0, "new": 0, "error": str(e)}

    return all_stats
