import asyncio
import random
import re
import time
import urllib.robotparser
from urllib.parse import urlparse

from playwright.async_api import (
    async_playwright,
    TimeoutError as PlaywrightTimeoutError,
)

# -----------------------
# GLOBAL PLAYWRIGHT STATE
# -----------------------

_playwright = None
_browser = None
_lock = asyncio.Lock()


async def get_browser():
    global _playwright, _browser

    async with _lock:
        if _browser is None or not _browser.is_connected():
            if _playwright is not None:
                await _playwright.stop()

            _playwright = await async_playwright().start()
            _browser = await _playwright.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--single-process",
                    "--disable-setuid-sandbox",
                ],
            )

    return _browser


def close_browser():
    """Called on app shutdown — schedules async cleanup."""
    global _browser, _playwright

    async def _close():
        global _browser, _playwright
        if _browser:
            await _browser.close()
            _browser = None
        if _playwright:
            await _playwright.stop()
            _playwright = None

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            loop.create_task(_close())
        else:
            loop.run_until_complete(_close())
    except Exception as e:
        print(f"Error closing browser: {e}")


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


async def remove_noise(page):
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
            await page.eval_on_selector_all(
                selector, "els => els.forEach(el => el.remove())"
            )
        except Exception:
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
    except Exception:
        return True  # safe fallback


# -----------------------
# CORE SCRAPE
# -----------------------


async def _scrape_once(
    url: str, proxy: dict | None = None, respect_robots=True
) -> dict:
    if respect_robots and not is_allowed_by_robots(url):
        raise Exception(f"Blocked by robots.txt: {url}")

    browser = await get_browser()

    context_options = {"user_agent": random.choice(USER_AGENTS)}
    if proxy:
        context_options["proxy"] = proxy

    context = await browser.new_context(**context_options)

    try:
        page = await context.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await remove_noise(page)

        title = await page.title()
        content = await page.locator("body").inner_text()

        return {
            "url": url,
            "title": title,
            "content": normalize_text(content),
        }
    except Exception as e:
        # If browser was closed/disconnected, force-reset it so next retry gets a fresh one
        if "closed" in str(e).lower() or "disconnected" in str(e).lower():
            global _browser, _playwright
            _browser = None  # forces get_browser() to relaunch on next attempt
        raise  # re-raise so scrape_page() retry loop handles it
    finally:
        try:
            await context.close()
        except Exception:
            pass  # context may already be dead, ignore


async def scrape_page(url: str, proxy: dict | None = None, respect_robots=True) -> dict:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return await _scrape_once(url, proxy, respect_robots)

        except PlaywrightTimeoutError:
            print(f"[Retry {attempt}] Timeout for {url}")

        except Exception as e:
            print(f"[Retry {attempt}] Error: {e}")

        await asyncio.sleep(BASE_BACKOFF**attempt)

    raise Exception(f"Failed to scrape {url} after {MAX_RETRIES} attempts")
