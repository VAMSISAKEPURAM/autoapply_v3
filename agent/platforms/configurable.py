"""
Data-driven JobPlatform adapters for Cutshort and Remote platforms (Wellfound, Himalayas, Turing, Uplers).
"""
from datetime import datetime
from typing import List, Dict, Any
from urllib.parse import quote_plus
from playwright.sync_api import Page

from .base import JobPlatform
from ..utils import setup_logger, random_delay, normalize_job_url, SCREENSHOTS_DIR
from ..db import upsert_job, is_job_already_applied, update_job_apply_status
from ..filters import filter_job_card, extract_experience_from_text


class ConfigurableJobPlatform(JobPlatform):
    """Shared parameterized adapter for modern web job portals."""

    name: str = "configurable"
    display_name: str = "Configurable"
    base_url: str = ""
    search_url_template: str = ""
    card_selectors: str = "article, div[class*='job'], div[class*='JobCard'], li[class*='job']"
    title_selectors: str = "a[href*='/job'], a[href*='/jobs/'], h2 a, h3 a, h2, h3"
    company_selectors: str = "[class*='company'], [data-test*='company']"
    location_selectors: str = "[class*='location'], [data-test*='location']"
    apply_button_selectors: List[str] = [
        "button:has-text('Easy Apply')",
        "button:has-text('Apply Now')",
        "button:has-text('Apply')",
        "a:has-text('Apply Now')",
        "a:has-text('Apply')",
    ]
    default_location: str = "Remote"

    def _build_search_url(self, keyword: str, location: str) -> str:
        kw_slug = keyword.strip().lower().replace(" ", "-")
        return self.search_url_template.format(
            keyword=quote_plus(keyword.strip()),
            keyword_slug=quote_plus(kw_slug),
            location=quote_plus(location.strip()),
        )

    def search_jobs(self, page: Page, settings: Dict[str, Any]) -> Dict[str, Any]:
        """Scrape job listings matching configured keywords and locations."""
        log = setup_logger(f"platform.{self.name}")
        search_cfg = settings.get("search", {})
        filters_cfg = settings.get("filters", {})
        keywords = search_cfg.get("keywords", ["Python Developer"])
        locations = search_cfg.get("locations", [self.default_location])
        max_pages = filters_cfg.get("max_pages_per_run", 2)

        stats = {"found": 0, "new": 0, "skipped": 0, "filtered": 0, "existing": 0}
        seen_urls = set()
        seen_search_urls = set()
        nav_words = {
            "jobs", "job", "remote jobs", "find jobs", "browse jobs", "saved jobs",
            "applied jobs", "my jobs", "job alerts", "all jobs", "view all", "see all",
            "login", "log in", "sign in", "sign up", "register", "companies", "salaries",
            "post a job", "for employers", "learn more", "read more", "home",
        }
        uses_location = "{location}" in self.search_url_template

        for keyword in keywords:
            loc_list = locations if uses_location else [self.default_location]
            for location in loc_list:
                search_url = self._build_search_url(keyword, location)
                if search_url in seen_search_urls:
                    continue
                seen_search_urls.add(search_url)
                log.info(f"[{self.display_name}] Searching '{keyword}' ({location}) -> {search_url}")

                try:
                    page.goto(search_url, wait_until="domcontentloaded", timeout=35000)
                    random_delay(2.5, 4.0)
                except Exception as e:
                    log.error(f"[{self.display_name}] Navigation failed: {e}")
                    continue

                for current_page in range(1, max_pages + 1):
                    for _ in range(2):
                        try:
                            page.evaluate("window.scrollBy({ top: 900, behavior: 'smooth' });")
                            random_delay(1.0, 1.8)
                        except Exception:
                            pass

                    cards = page.locator(self.card_selectors).all()
                    if not cards:
                        random_delay(2.0, 3.0)
                        cards = page.locator(self.card_selectors).all()
                    if not cards:
                        cards = page.locator("a[href*='/jobs/'], a[href*='/job/'], a[href*='/role/']").all()
                    if not cards:
                        try:
                            p_title = page.title()
                        except Exception:
                            p_title = "Unknown"
                        log.warning(f"[{self.display_name}] No job cards found on page {current_page} (title='{p_title}', url='{page.url}').")
                        break

                    log.info(f"[{self.display_name}] Evaluating up to {min(len(cards), 40)} of {len(cards)} elements on page {current_page}.")

                    page_new = 0
                    page_filtered = 0
                    for card in cards[:40]:
                        try:
                            tag_name = card.evaluate("el => el.tagName.toLowerCase()")
                            if tag_name == "a":
                                title_el = card
                            else:
                                title_el = card.locator(self.title_selectors).first
                                if title_el.count() == 0:
                                    continue

                            title = " ".join((title_el.inner_text() or "").split()).strip()
                            if not title or len(title) < 4 or title.lower() in nav_words:
                                continue

                            raw_href = title_el.get_attribute("href") or ""
                            if not raw_href:
                                link_el = card.locator("a[href]").first
                                raw_href = link_el.get_attribute("href") or "" if link_el.count() > 0 else ""

                            if not raw_href or raw_href.startswith(("#", "javascript:", "mailto:")):
                                continue

                            # Skip generic index/auth paths that are not individual job postings
                            low_href = raw_href.lower().split("?")[0].rstrip("/")
                            if any(bad in low_href for bad in ("/login", "/signup", "/register", "/applied", "/saved", "/alerts", "/companies")):
                                continue
                            if low_href in ("", "/jobs", "/job", "/role", self.base_url.rstrip("/") + "/jobs"):
                                continue

                            if raw_href.startswith("http"):
                                clean_url = normalize_job_url(raw_href)
                            else:
                                clean_url = f"{self.base_url.rstrip('/')}/{raw_href.lstrip('/').split('?')[0]}"

                            if not clean_url or clean_url in seen_urls:
                                continue
                            seen_urls.add(clean_url)
                            stats["found"] += 1

                            comp_el = card.locator(self.company_selectors).first if tag_name != "a" else None
                            company = comp_el.inner_text().strip() if (comp_el is not None and comp_el.count() > 0) else ""

                            loc_el = card.locator(self.location_selectors).first if tag_name != "a" else None
                            loc_text = loc_el.inner_text().strip() if (loc_el is not None and loc_el.count() > 0) else self.default_location

                            card_text = ""
                            try:
                                card_text = (card.inner_text() or "")[:400]
                            except Exception:
                                pass
                            inferred_exp = extract_experience_from_text(f"{title} {card_text}")

                            job_data = {
                                "url": clean_url,
                                "title": title[:160],
                                "company": company[:120],
                                "location": loc_text[:100],
                                "experience": inferred_exp or "",
                                "skills": keyword,
                                "posted_date": "Recently",
                                "apply_type": f"{self.name}_apply",
                                "description": f"{self.display_name} listing: {card_text[:300]}" if card_text else f"{self.display_name} listing for {title} at {company}",
                                "platform": self.name,
                            }

                            passed, reason = filter_job_card(job_data, settings)
                            if not passed:
                                stats["filtered"] += 1
                                page_filtered += 1
                                log.debug(f"[{self.display_name} Filter] Discarded '{title}': {reason}")
                                continue

                            is_new = upsert_job(job_data)
                            if is_new:
                                stats["new"] += 1
                                page_new += 1
                                log.info(f"[{self.display_name} Filter] Saved: '{job_data['title']}' | {job_data['company']} | {job_data['location']} ({clean_url})")
                            else:
                                stats["existing"] += 1
                                stats["skipped"] += 1
                        except Exception as e:
                            log.warning(f"[{self.display_name}] Card parse/save error: {e}")

                    log.info(f"[{self.display_name}] Page {current_page}: {page_new} newly saved, {page_filtered} filtered.")
                    break

        return stats

    def apply(self, page: Page, job: Dict[str, Any], settings: Dict[str, Any], resume_text: str) -> str:
        """Open job listing and click native apply button or stage for dry-run."""
        log = setup_logger(f"platform.{self.name}")
        job_id = job["id"]
        url = job["url"]
        dry_run = settings.get("execution", {}).get("dry_run", True)

        if is_job_already_applied(self.name, url):
            return "already applied"

        try:
            page.goto(url, wait_until="domcontentloaded", timeout=35000)
            random_delay(2.0, 3.5)
        except Exception as e:
            log.error(f"[{self.display_name}] Navigation failed for Job #{job_id}: {e}")
            update_job_apply_status(job_id, "failed", error_message=str(e))
            return "failed"

        apply_btn = None
        for sel in self.apply_button_selectors:
            loc = page.locator(sel).first
            try:
                if loc.count() > 0 and loc.is_visible(timeout=1500):
                    apply_btn = loc
                    break
            except Exception:
                pass

        if not apply_btn:
            update_job_apply_status(job_id, "manual_needed", error_message=f"Apply button not found on {self.display_name}")
            return "manual_needed"

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_path = SCREENSHOTS_DIR / f"{self.name}_staged_{job_id}_{timestamp}.png"
        try:
            SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(screenshot_path))
        except Exception:
            pass

        if dry_run:
            update_job_apply_status(job_id, "staged", screenshot_path=str(screenshot_path))
            return "staged"

        try:
            apply_btn.click()
            random_delay(2.0, 3.5)

            # Fill any screening modal inputs before submitting
            from ..application.applier import answer_screening_questions_with_llm
            for inp in page.locator("div[role='dialog'] input[type='text']:visible, div[role='dialog'] textarea:visible, form input[type='text']:visible, form textarea:visible").all():
                try:
                    if inp.input_value().strip():
                        continue
                    lbl = inp.get_attribute("placeholder") or inp.get_attribute("aria-label") or inp.get_attribute("name") or "Application question"
                    ans = answer_screening_questions_with_llm(resume_text, job.get("title", ""), lbl)
                    inp.fill(ans)
                    random_delay(0.4, 0.8)
                except Exception:
                    pass

            for submit_sel in ("button:has-text('Submit application')", "button:has-text('Submit')", "button:has-text('Send application')"):
                sub = page.locator(submit_sel).first
                if sub.count() > 0 and sub.is_visible(timeout=1000):
                    sub.click(force=True)
                    random_delay(1.5, 2.5)
                    break

            update_job_apply_status(job_id, "applied", screenshot_path=str(screenshot_path))
            return "applied"
        except Exception as e:
            update_job_apply_status(job_id, "failed", error_message=str(e))
            return "failed"

    def handle_screening_questions(self, page: Page, job: Dict[str, Any], resume_text: str) -> List[Dict[str, str]]:
        """Return empty screening QA list by default when no custom modal is detected."""
        return []


class CutshortPlatform(ConfigurableJobPlatform):
    """Cutshort startup & tech hiring platform adapter."""

    name = "cutshort"
    display_name = "Cutshort"
    base_url = "https://cutshort.io"
    search_url_template = "https://cutshort.io/jobs/{keyword_slug}-jobs"
    default_location = "Bengaluru"


class WellfoundPlatform(ConfigurableJobPlatform):
    """Wellfound (formerly AngelList Talent) remote & startup jobs adapter."""

    name = "wellfound"
    display_name = "Wellfound"
    base_url = "https://wellfound.com"
    search_url_template = "https://wellfound.com/jobs?query={keyword}"
    card_selectors = "div[data-test='JobSearchResult'], div[data-test='StartupResult'], a[href*='/jobs/'][class*='job'], div[class*='styles_component'] a[href*='/jobs/']"
    title_selectors = "a[href*='/jobs/'], h2, h3"
    default_location = "Remote"


class HimalayasPlatform(ConfigurableJobPlatform):
    """Himalayas remote jobs platform adapter."""

    name = "himalayas"
    display_name = "Himalayas"
    base_url = "https://himalayas.app"
    search_url_template = "https://himalayas.app/jobs?q={keyword}"
    default_location = "Remote"


class TuringPlatform(ConfigurableJobPlatform):
    """Turing remote developer jobs platform adapter."""

    name = "turing"
    display_name = "Turing"
    base_url = "https://work.turing.com"
    search_url_template = "https://work.turing.com/jobs?search={keyword}"
    default_location = "Remote"


class UplersPlatform(ConfigurableJobPlatform):
    """Uplers remote tech talent platform adapter."""

    name = "uplers"
    display_name = "Uplers"
    base_url = "https://platform.uplers.com"
    search_url_template = "https://platform.uplers.com/jobs?search={keyword}"
    default_location = "Remote"
