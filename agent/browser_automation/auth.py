import json
import shutil
import time
from pathlib import Path
from typing import Optional, Tuple, Dict, Any, List
from playwright.sync_api import Playwright, Browser, BrowserContext, Page

from .utils import DATA_DIR, PROFILES_DIR, SESSIONS_DIR, setup_logger, get_browser_context_args, random_delay

logger = setup_logger("auth")

# Site-specific auth configurations
PLATFORM_AUTH_CONFIG: Dict[str, Dict[str, Any]] = {
    "naukri": {
        "display_name": "Naukri.com",
        "login_url": "https://www.naukri.com/nlogin/login",
        "profile_url": "https://www.naukri.com/mnjuser/profile",
        "logged_in_selectors": [
            ".user-name",
            ".user-profile",
            ".nI-gNb-drawer__icon",
            "a[href*='/profile']",
            ".profile-name",
            ".complete-profile",
            ".quick-links"
        ],
        "login_redirect_patterns": ["nlogin/login", "login"]
    },
    "linkedin": {
        "display_name": "LinkedIn",
        "login_url": "https://www.linkedin.com/login",
        "profile_url": "https://www.linkedin.com/feed/",
        "logged_in_selectors": [
            "a[href*='/in/']",
            "a[href*='/feed']",
            "nav.global-nav",
            "img.global-nav__me-photo",
            "div[data-identity-member-id]",
            ".feed-identity-module",
            ".global-nav__primary-link",
            "button[aria-label*='Profile']",
            "button[aria-label*='Me']"
        ],
        "login_redirect_patterns": ["linkedin.com/login", "uas/login", "checkpoint/challenge"]
    },
    "foundit": {
        "display_name": "Foundit (Monster)",
        "login_url": "https://www.foundit.in/seeker/login",
        "profile_url": "https://www.foundit.in/seeker/profile",
        "logged_in_selectors": [
            ".user-profile-summary",
            "a[href*='/profile']",
            ".user-avatar",
            "div[class*='userName']",
            ".userProfileSec"
        ],
        "login_redirect_patterns": ["seeker/login", "login"]
    },
    "indeed": {
        "display_name": "Indeed",
        "login_url": "https://secure.indeed.com/auth",
        "profile_url": "https://myjobs.indeed.com/",
        "logged_in_selectors": [
            "div[data-gnav-element='profile']",
            "a[href*='/account']",
            "button[id*='AccountMenu']",
            ".gnav-AccountMenu",
            "button[data-testid='header-user-menu']",
            "a[data-gnav-element='user-avatar']"
        ],
        "login_redirect_patterns": ["secure.indeed.com/auth", "account/login"]
    },
    "cutshort": {
        "display_name": "Cutshort",
        "login_url": "https://cutshort.io/login",
        "profile_url": "https://cutshort.io/profile",
        "logged_in_selectors": [
            "a[href*='/profile']",
            "a[href*='/jobs']",
            "button[aria-label*='Profile']",
            "img[alt*='avatar']",
            ".user-avatar",
            ".profile-menu"
        ],
        "login_redirect_patterns": ["cutshort.io/login", "login"]
    },
    "instahyre": {
        "display_name": "Instahyre",
        "login_url": "https://www.instahyre.com/login/",
        "profile_url": "https://www.instahyre.com/candidate/opportunities/",
        "logged_in_selectors": [
            "a[href*='/candidate/profile']",
            ".candidate-header",
            ".profile-dropdown",
            "span:has-text('Opportunities')",
            "div.candidate-nav"
        ],
        "login_redirect_patterns": ["instahyre.com/login", "candidate/login"]
    },
    "wellfound": {
        "display_name": "Wellfound",
        "login_url": "https://wellfound.com/login",
        "profile_url": "https://wellfound.com/jobs",
        "logged_in_selectors": [
            "a[href*='/profile']",
            "a[href*='/jobs/applied']",
            "button[data-test='UserMenu']",
            "[data-test='TopNav-UserAvatar']",
            "a[href*='/settings']"
        ],
        "login_redirect_patterns": ["wellfound.com/login", "users/sign_in"]
    },
    "himalayas": {
        "display_name": "Himalayas",
        "login_url": "https://himalayas.app/login",
        "profile_url": "https://himalayas.app/home",
        "logged_in_selectors": [
            "a[href*='/home']",
            "a[href*='/profile']",
            "a[href*='/account']",
            "a[href*='/saved-jobs']",
            "button[aria-label*='Account']",
            "button[aria-label*='Profile']"
        ],
        "login_redirect_patterns": ["himalayas.app/login", "sign_in"]
    },
    "turing": {
        "display_name": "Turing",
        "login_url": "https://work.turing.com/",
        "profile_url": "https://work.turing.com/",
        "logged_in_selectors": [
            "a[href*='/dashboard']",
            "a[href*='/profile']",
            "a[href*='/jobs']",
            ".user-avatar",
            "button[aria-label*='Profile']"
        ],
        "login_redirect_patterns": ["developers.turing.com/login", "accounts.turing.com", "work.turing.com/login"]
    },
    "uplers": {
        "display_name": "Uplers",
        "login_url": "https://platform.uplers.com/",
        "profile_url": "https://platform.uplers.com/",
        "logged_in_selectors": [
            "a[href*='/dashboard']",
            "a[href*='/profile']",
            "a[href*='/jobs']",
            ".user-profile",
            ".profile-avatar"
        ],
        "login_redirect_patterns": ["talent.uplers.com/login", "uplers.com/login", "accounts.google.com"]
    }
}


def get_platform_session_file(platform: str = "naukri") -> Path:
    """Get the storage state session JSON file path for a specific platform."""
    p_name = platform.lower()
    platform_file = SESSIONS_DIR / f"{p_name}.json"
    
    # Backward compatibility for existing Naukri session at data/session.json
    if p_name == "naukri" and not platform_file.exists():
        legacy_file = DATA_DIR / "session.json"
        if legacy_file.exists() and legacy_file.stat().st_size > 10:
            shutil.copy(legacy_file, platform_file)
            logger.info("Migrated existing Naukri session to data/sessions/naukri.json")
            
    return platform_file


def get_platform_profile_dir(platform: str = "naukri") -> Path:
    """Get persistent browser profile folder path: profiles/<platform>/."""
    profile_dir = PROFILES_DIR / platform.lower()
    profile_dir.mkdir(parents=True, exist_ok=True)
    return profile_dir


def has_platform_session(platform: str = "naukri") -> bool:
    """Check if session file exists with content."""
    session_file = get_platform_session_file(platform)
    return session_file.exists() and session_file.stat().st_size > 10


def reset_platform_session(platform: Optional[str] = None) -> List[str]:
    """
    Remove saved session files and profile directories for a platform or all platforms.
    If platform is None or 'all', resets all platforms.
    Returns list of deleted/reset items.
    """
    deleted_items = []
    
    if platform is None or platform.lower() == "all":
        # Remove all json session files
        if SESSIONS_DIR.exists():
            for f in SESSIONS_DIR.glob("*.json"):
                try:
                    f.unlink()
                    deleted_items.append(f"data/sessions/{f.name}")
                except Exception as e:
                    logger.warning(f"Failed to delete session file {f}: {e}")
        # Legacy session file
        legacy_file = DATA_DIR / "session.json"
        if legacy_file.exists():
            try:
                legacy_file.unlink()
                deleted_items.append("data/session.json (legacy)")
            except Exception as e:
                logger.warning(f"Failed to delete legacy session file: {e}")
        # Clear profile directories
        if PROFILES_DIR.exists():
            for p_dir in PROFILES_DIR.iterdir():
                if p_dir.is_dir():
                    shutil.rmtree(p_dir, ignore_errors=True)
                    p_dir.mkdir(parents=True, exist_ok=True)
                    deleted_items.append(f"profiles/{p_dir.name}/")
    else:
        p_name = platform.lower()
        sess_file = SESSIONS_DIR / f"{p_name}.json"
        if sess_file.exists():
            try:
                sess_file.unlink()
                deleted_items.append(f"data/sessions/{sess_file.name}")
            except Exception as e:
                logger.warning(f"Failed to delete session file {sess_file}: {e}")
        if p_name == "naukri":
            legacy_file = DATA_DIR / "session.json"
            if legacy_file.exists():
                try:
                    legacy_file.unlink()
                    deleted_items.append("data/session.json (legacy)")
                except Exception as e:
                    logger.warning(f"Failed to delete legacy session file: {e}")
        p_dir = PROFILES_DIR / p_name
        if p_dir.exists():
            shutil.rmtree(p_dir, ignore_errors=True)
            p_dir.mkdir(parents=True, exist_ok=True)
            deleted_items.append(f"profiles/{p_name}/")

    logger.info(f"Session reset completed for platform={platform}. Items removed: {deleted_items}")
    return deleted_items


def create_platform_context(
    playwright: Playwright, 
    platform: str = "naukri", 
    headless: bool = False, 
    use_session: bool = True
) -> Tuple[Browser, BrowserContext]:
    """Launch stealth browser instance with platform session persistence."""
    launch_args = [
        "--disable-blink-features=AutomationControlled",
        "--start-maximized",
        "--new-window",
        "--window-position=100,100",
        "--no-sandbox",
        "--disable-setuid-sandbox",
        "--disable-infobars"
    ]
    
    try:
        browser = playwright.chromium.launch(
            headless=headless,
            channel="chrome",
            args=launch_args
        )
    except Exception:
        try:
            browser = playwright.chromium.launch(
                headless=headless,
                channel="msedge",
                args=launch_args
            )
        except Exception:
            browser = playwright.chromium.launch(
                headless=headless,
                args=launch_args
            )
    
    context_options = get_browser_context_args()
    session_file = get_platform_session_file(platform)
    
    if use_session and has_platform_session(platform):
        logger.info(f"[{platform}] Loading existing session from {session_file}")
        context_options["storage_state"] = str(session_file)
    
    context = browser.new_context(**context_options)
    
    # Anti-bot stealth init script
    context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
    """)
    
    return browser, context


def is_platform_session_valid(page: Page, platform: str = "naukri") -> bool:
    """
    Check if the current browser session is logged in for a platform.
    Navigates to the platform's profile/dashboard URL and inspects indicators.
    """
    config = PLATFORM_AUTH_CONFIG.get(platform.lower(), {})
    profile_url = config.get("profile_url")
    if not profile_url:
        return True

    try:
        logger.info(f"[{platform}] Validating session on {profile_url}...")
        page.goto(profile_url, wait_until="domcontentloaded", timeout=25000)
        random_delay(2.0, 3.5)
        
        current_url = page.url.lower()
        redirect_patterns = config.get("login_redirect_patterns", ["login"])
        for pattern in redirect_patterns:
            if pattern in current_url:
                logger.warning(f"[{platform}] Redirected to login page ({page.url}). Session is invalid/expired.")
                return False

        # First check logged in selectors (any visible element, not just first)
        selectors = config.get("logged_in_selectors", [])
        for selector in selectors:
            locs = page.locator(selector).all()
            for loc in locs[:6]:
                try:
                    if loc.is_visible(timeout=1000):
                        logger.info(f"[{platform}] Session valid! Detected indicator: {selector}")
                        return True
                except Exception:
                    pass

        # URL based validation fallbacks if no redirect to login occurred
        p_low = platform.lower()
        if p_low == "linkedin" and ("linkedin.com/feed" in current_url or "linkedin.com/in" in current_url) and "login" not in current_url:
            logger.info("[linkedin] Session valid! Current URL is in LinkedIn feed/profile.")
            return True
        if p_low == "himalayas" and "himalayas.app/home" in current_url and "login" not in current_url:
            logger.info("[himalayas] Session valid! Current URL is in Himalayas home.")
            return True
        if p_low == "turing" and ("work.turing.com" in current_url or "developers.turing.com/dashboard" in current_url) and "login" not in current_url:
            logger.info("[turing] Session valid! Current URL is in Turing workspace.")
            return True
        if p_low == "uplers" and ("platform.uplers.com" in current_url or "talent.uplers.com/dashboard" in current_url) and "login" not in current_url and "auth" not in current_url:
            logger.info("[uplers] Session valid! Current URL is in Uplers workspace.")
            return True

        return False
    except Exception as e:
        logger.warning(f"[{platform}] Session validation check encountered notice: {e}")
        # If navigation was still on profile/feed and not login page, don't immediately fail
        try:
            cur = page.url.lower()
            if platform.lower() == "linkedin" and "linkedin.com/feed" in cur and "login" not in cur:
                return True
        except Exception:
            pass
        return False


def login_platform_interactive(playwright: Playwright, platform: str = "naukri") -> bool:
    """
    Open platform login page in a visible browser for human login (OTP, CAPTCHA).
    Saves session storage state and persistent profile upon completion.
    NEVER asks for, stores, or hard-codes credentials.
    """
    config = PLATFORM_AUTH_CONFIG.get(platform.lower(), {
        "display_name": platform.capitalize(),
        "login_url": f"https://www.{platform}.com/login"
    })
    
    display_name = config.get("display_name", platform.capitalize())
    login_url = config.get("login_url")
    session_file = get_platform_session_file(platform)

    logger.info(f"[{platform}] Starting interactive login flow...")
    browser, context = create_platform_context(playwright, platform=platform, headless=False, use_session=False)
    page = context.new_page()

    try:
        try:
            page.goto(login_url, wait_until="commit", timeout=45000)
        except Exception as e:
            logger.warning(f"[{platform}] Notice during page.goto: {e} (keeping browser open for user login)")

        print("\n" + "=" * 65)
        print(f"  {display_name.upper()} MANUAL LOGIN REQUIRED")
        print("=" * 65)
        print(f" 1. A visible browser has opened with the {display_name} login page.")
        print(" 2. Log in manually (enter credentials, complete OTP/CAPTCHA).")
        print(" 3. Your session is auto-saved as soon as you log in!")
        print("=" * 65 + "\n")

        # Automatically watch for login completion or browser closure
        start_time = time.time()
        max_wait_seconds = 600  # 10 minutes timeout
        login_detected = False

        while time.time() - start_time < max_wait_seconds:
            if not browser.is_connected() or page.is_closed():
                logger.info(f"[{platform}] Browser window was closed by user.")
                break

            try:
                current_url = page.url.lower()
                cookies = context.cookies()
                redirect_patterns = config.get("login_redirect_patterns", ["login"])
                oauth_in_progress_patterns = (
                    "accounts.google.com",
                    "login.microsoftonline.com",
                    "appleid.apple.com",
                    "github.com/login",
                    "/oauth/",
                    "signin/oauth",
                )
                is_on_login_page = any(pat in current_url for pat in redirect_patterns) or any(
                    pat in current_url for pat in oauth_in_progress_patterns
                )

                # Check if cookies were set and URL redirected to authenticated area
                auth_cookies = [
                    c for c in cookies 
                    if c["name"].lower() in ("li_at", "naukri_auth", "surf", "user", "jsessionid", "csrftoken", "sessionid", "auth_token", "_naukri_auth")
                ]
                if (auth_cookies or len(cookies) >= 3) and not is_on_login_page:
                    logger.info(f"[{platform}] Successful login detected at {current_url}!")
                    context.storage_state(path=str(session_file))
                    login_detected = True
                    time.sleep(1.5)
                    break

                # Also inspect logged-in selectors
                for sel in config.get("logged_in_selectors", []):
                    try:
                        if page.locator(sel).first.is_visible(timeout=300):
                            logger.info(f"[{platform}] Logged-in indicator detected: {sel}")
                            context.storage_state(path=str(session_file))
                            login_detected = True
                            time.sleep(1.5)
                            break
                    except Exception:
                        pass

                if login_detected:
                    break
            except Exception:
                pass

            time.sleep(1.5)

        # Ensure session is saved if browser was closed or logged in
        if browser.is_connected() and not login_detected:
            try:
                context.storage_state(path=str(session_file))
            except Exception:
                pass

        # Validate saved session JSON file
        valid_saved_file = False
        if session_file.exists():
            try:
                with open(session_file, "r", encoding="utf-8") as sf:
                    sdata = json.load(sf)
                    if isinstance(sdata, dict) and (sdata.get("cookies") or sdata.get("origins")):
                        valid_saved_file = True
            except Exception:
                valid_saved_file = False

            if not valid_saved_file:
                logger.warning(f"Session file for {platform} was empty or corrupted. Removing.")
                try:
                    session_file.unlink()
                except Exception:
                    pass

        if valid_saved_file:
            # Also persist session JSON to Neon Postgres so logins survive restarts/logins
            try:
                from backend.app.services.auth_service import get_active_user_session
                from backend.app.database.neon_pg import is_neon_enabled, pg_save_platform_session
                active_user = get_active_user_session()
                if active_user and active_user.get("id") and is_neon_enabled():
                    raw_json = session_file.read_text(encoding="utf-8")
                    pg_save_platform_session(int(active_user["id"]), platform.lower(), raw_json)
                    logger.info(f"[{platform}] Synced platform session to Neon Postgres for user {active_user['id']}.")
            except Exception as sync_err:
                logger.warning(f"[{platform}] Could not sync session to Neon (local session still saved): {sync_err}")

            print(f"[SUCCESS] Session for {display_name} saved successfully to {session_file}!\n")
            logger.info(f"[{platform}] Session verified and saved successfully.")
            return True
        else:
            print(f"[WARNING] Login was not completed for {display_name}.\n")
            return False

    except Exception as e:
        logger.error(f"Error during interactive login on {platform}: {e}")
        return False
    finally:
        try:
            if browser.is_connected():
                browser.close()
        except Exception:
            pass


def ensure_authenticated_context(
    playwright: Playwright, 
    platform: str = "naukri", 
    headless: bool = False
) -> Tuple[Optional[Browser], Optional[BrowserContext]]:
    """
    Ensure a valid session exists for the platform.
    If session is missing or expired, logs warning to run login_<site>.bat and returns (None, None).
    """
    if not has_platform_session(platform):
        logger.warning(f"Session expired or not found for {platform}. Run login_{platform}.bat to authenticate.")
        print(f"\n[WARNING] Session expired for {platform}. Run login_{platform}.bat to login.\n")
        return None, None

    browser, context = create_platform_context(playwright, platform=platform, headless=headless, use_session=True)
    page = context.new_page()
    
    if not is_platform_session_valid(page, platform=platform):
        logger.warning(f"Session expired, run login_{platform}.bat")
        print(f"\n[WARNING] Session expired, run login_{platform}.bat\n")
        page.close()
        browser.close()
        return None, None

    page.close()
    return browser, context


# Aliases for backward compatibility
SESSION_FILE = get_platform_session_file("naukri")
get_session_path = lambda: get_platform_session_file("naukri")
has_saved_session = lambda: has_platform_session("naukri")
create_browser_context = lambda p, headless=False, use_session=True, **kwargs: create_platform_context(p, kwargs.get("platform", "naukri"), headless, use_session)
is_session_valid = lambda page, timeout=10000, **kwargs: is_platform_session_valid(page, kwargs.get("platform", "naukri"))
login_interactive = lambda p, headless=False, **kwargs: login_platform_interactive(p, kwargs.get("platform", "naukri"))


if __name__ == "__main__":
    import sys
    from playwright.sync_api import sync_playwright

    # Accept CLI syntax: python -m agent.browser_automation.auth [login|check] [platform]
    target_platform = "naukri"
    action = "login"
    args = [a for a in sys.argv[1:]]

    for a in args:
        if a.lower() in ("login", "check", "verify", "reset"):
            action = a.lower()
        elif a.lower() in PLATFORM_AUTH_CONFIG:
            target_platform = a.lower()

    if action == "login":
        print(f"\n[INFO] Starting interactive login for {target_platform.upper()} in visible Chrome...")
        with sync_playwright() as p:
            login_platform_interactive(p, platform=target_platform)
    elif action in ("check", "verify"):
        with sync_playwright() as p:
            b, ctx = ensure_authenticated_context(p, platform=target_platform, headless=True)
            if b:
                print(f"[OK] Session for {target_platform} is active and valid.")
                b.close()
            else:
                print(f"[EXPIRED] Session for {target_platform} is expired or invalid.")
    elif action == "reset":
        reset_platform_session(target_platform)
        print(f"[OK] Reset session for {target_platform}.")

