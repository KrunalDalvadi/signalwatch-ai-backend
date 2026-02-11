from playwright.sync_api import sync_playwright, TimeoutError
import random
import time
import re
import urllib.robotparser
from urllib.parse import urlparse


# -----------------------
# GLOBAL PLAYWRIGHT STATE
# -----------------------

_playwright = None
_browser = None


def get_browser(proxy: dict | None = None):
    global _playwright, _browser

    # If browser exists, check if it's alive
    if _browser:
        try:
            # lightweight health check
            _browser.contexts
            return _browser
        except:
            print("⚠ Browser instance dead. Relaunching...")
            _browser = None

    # Launch new browser
    if not _playwright:
        _playwright = sync_playwright().start()

    launch_args = {"headless": True}
    if proxy:
        launch_args["proxy"] = proxy

    print("🚀 Launching browser instance")
    _browser = _playwright.chromium.launch(**launch_args)

    return _browser


def close_browser():
    global _browser, _playwright

    if _browser:
        _browser.close()
        _browser = None

    if _playwright:
        _playwright.stop()
        _playwright = None


# -----------------------
# CONFIG
# -----------------------

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
    "Mozilla/5.0 (X11; Linux x86_64)",
]

MAX_RETRIES = 3
BASE_BACKOFF = 2


# -----------------------
# TEXT HELPERS
# -----------------------


def normalize_text(text: str) -> str:
    text = text.lower()

    text = re.sub(r"\s+", " ", text)

    text = re.sub(r"\b\d+\b", "", text)

    text = re.sub(r"[^\w\s%₹$€£]", "", text)

    return text.strip()


def remove_noise(page):
    selectors = [
        "script",
        "style",
        "noscript",
        "nav",
        "header",
        "footer",
        "[role='navigation']",
        "[aria-label*='cookie']",
        "[id*='cookie']",
        "[class*='cookie']",
        "[class*='modal']",
        "[class*='popup']",
    ]

    for selector in selectors:
        try:
            page.eval_on_selector_all(selector, "els => els.forEach(el => el.remove())")
        except:
            pass


# -----------------------
# ROBOTS HANDLER
# -----------------------


def is_allowed_by_robots(url: str, user_agent: str = "*") -> bool:
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(user_agent, url)
    except:
        # If robots.txt fails, allow crawl (safe fallback)
        return True


# -----------------------
# CORE SCRAPE
# -----------------------


def _scrape_once(url: str, proxy: dict | None = None, respect_robots=True) -> dict:
    if respect_robots:
        if not is_allowed_by_robots(url):
            raise Exception(f"Blocked by robots.txt: {url}")

    browser = get_browser(proxy)

    context = browser.new_context(user_agent=random.choice(USER_AGENTS))

    page = context.new_page()

    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    # page.wait_for_timeout(2000)

    remove_noise(page)

    title = page.title()
    content = page.locator("body").inner_text()

    context.close()

    return {
        "url": url,
        "title": title,
        "content": normalize_text(content),
    }


def scrape_page(url: str, proxy: dict | None = None, respect_robots=True) -> dict:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return _scrape_once(url, proxy, respect_robots)

        except TimeoutError:
            print(f"[Retry {attempt}] Timeout for {url}")

        except Exception as e:
            print(f"[Retry {attempt}] Error:", e)

        sleep_time = BASE_BACKOFF**attempt
        time.sleep(sleep_time)

    raise Exception(f"Failed to scrape {url} after {MAX_RETRIES} attempts")
