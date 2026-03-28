# app/services/process_snapshot.py

import hashlib
from difflib import SequenceMatcher

from app.database.session import get_session
from app.database.repositories.snapshot_repo import SnapshotRepository
from app.database.repositories.page_repo import PageRepository
from app.database.repositories.competitor_repo import CompetitorRepository
from app.database.repositories.data_source_repo import DataSourceRepository
from app.scrapers.page_scraper import scrape_page
from app.services.process_diff import process_and_store_diff


def compute_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def quick_similarity(old: str, new: str, threshold: float = 0.90):
    sample_size = 8000
    old_sample = old[:sample_size]
    new_sample = new[:sample_size]
    ratio = SequenceMatcher(None, old_sample, new_sample).ratio()
    return ratio >= threshold


def is_change_significant(old: str, new: str, min_length_diff: int = 10):
    return abs(len(new) - len(old)) > min_length_diff


async def save_snapshot(data_source_id: int):
    db = get_session()
    try:
        data_source = DataSourceRepository.get_by_id(db, data_source_id)
        if not data_source:
            raise ValueError("Invalid data_source_id")

        url = data_source.url
        project = data_source.project
        org = project.organization

        competitor = CompetitorRepository.get_or_create(
            db=db,
            org_id=org.id,
            domain="stripe.com",
        )

        page = PageRepository.get_or_create(
            db=db,
            competitor_id=competitor.id,
            url=url,
        )

        # ✅ await the async scrape
        scraped = await scrape_page(
            url,
            respect_robots=(
                data_source.respect_robots
                if hasattr(data_source, "respect_robots")
                else True
            ),
        )

        content = scraped["content"]
        content_hash = compute_hash(content)

        last = SnapshotRepository.get_latest_by_page(db, page.id)

        if last and last.content_hash == content_hash:
            print("Exact hash match — no change")
            return {"status": "unchanged"}

        new_snapshot = SnapshotRepository.create(
            db=db,
            page=page,
            data_source_id=data_source.id,
            content=content,
            content_hash=content_hash,
        )

        print(f"Snapshot stored: {new_snapshot.id}")

        if last:
            try:
                diff_result = process_and_store_diff(
                    old_snapshot=last,
                    new_snapshot=new_snapshot,
                )
                print("Diff pipeline result:", diff_result)
            except Exception as e:
                print("Diff/AI failed but snapshot stored:", e)

        return {"status": "snapshot_saved"}

    finally:
        db.close()


async def process_snapshot(data_source_id: int):
    return await save_snapshot(data_source_id)
