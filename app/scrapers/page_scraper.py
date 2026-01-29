from playwright.sync_api import sync_playwright
import re


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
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
        page.eval_on_selector_all(selector, "els => els.forEach(el => el.remove())")


def scrape_page(url: str) -> dict:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(2500)

        # 🔥 remove junk FIRST
        remove_noise(page)

        title = page.title()

        # ✅ ALWAYS extract visible text
        content = page.locator("body").inner_text()

        browser.close()

        return {"url": url, "title": title, "content": normalize_text(content)}


if __name__ == "__main__":
    result = scrape_page("https://stripe.com/pricing")
    print("Title:", result["title"])
    print("Content snippet:", result["content"][:800])
