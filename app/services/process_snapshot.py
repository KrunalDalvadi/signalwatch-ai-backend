# app/services/process_snapshot.py
import asyncio
import hashlib
from difflib import SequenceMatcher
from urllib.parse import urlparse

from app.database.session import SessionLocal
from app.database.repositories.snapshot_repo import SnapshotRepository
from app.database.repositories.page_repo import PageRepository
from app.database.repositories.competitor_repo import CompetitorRepository
from app.database.repositories.data_source_repo import DataSourceRepository
from app.scrapers.page_scraper import scrape_page
from app.services.process_diff import process_and_store_diff


def compute_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def extract_domain(url: str) -> str:
    """Derive clean domain from URL — never hardcoded."""
    try:
        parsed = urlparse(url)
        return parsed.netloc.replace("www.", "") or url
    except Exception:
        return url


def quick_similarity(old: str, new: str, threshold: float = 0.90) -> bool:
    sample_size = 8000
    ratio = SequenceMatcher(None, old[:sample_size], new[:sample_size]).ratio()
    return ratio >= threshold


async def save_snapshot(data_source_id: int):
    db = SessionLocal()
    try:
        data_source = DataSourceRepository.get_by_id(db, data_source_id)
        if not data_source:
            raise ValueError(f"Invalid data_source_id: {data_source_id}")

        url = data_source.url
        project = data_source.project
        org = project.organization

        # ✅ FIX: derive domain from the actual URL, not hardcoded
        domain = extract_domain(url)

        competitor = CompetitorRepository.get_or_create(
            db=db,
            org_id=org.id,
            domain=domain,
        )

        page = PageRepository.get_or_create(
            db=db,
            competitor_id=competitor.id,
            url=url,
        )

        # ✅ Spec: robots.txt respect toggle + crawl delay control per data source
        respect_robots = getattr(data_source, "respect_robots", True)
        crawl_delay = getattr(data_source, "crawl_delay", 2.0)

        if crawl_delay and crawl_delay > 0:
            await asyncio.sleep(crawl_delay)

        scraped = await scrape_page(url, respect_robots=respect_robots)

        content = scraped["content"]
        content_hash = compute_hash(content)

        last = SnapshotRepository.get_latest_by_page(db, page.id)

        if last and last.content_hash == content_hash:
            print(f"[{url}] No change — hash match")
            return {"status": "unchanged"}

        new_snapshot = SnapshotRepository.create(
            db=db,
            page=page,
            data_source_id=data_source.id,
            content=content,
            content_hash=content_hash,
        )

        print(f"Snapshot stored: {new_snapshot.id} for {url}")

        if last:
            try:
                diff_result = process_and_store_diff(
                    old_snapshot=last,
                    new_snapshot=new_snapshot,
                )
                print("Diff pipeline result:", diff_result)
            except Exception as e:
                print(f"Diff/AI failed but snapshot stored: {e}")

        return {"status": "snapshot_saved"}

    finally:
        db.close()


async def process_snapshot(data_source_id: int):
    return await save_snapshot(data_source_id)
