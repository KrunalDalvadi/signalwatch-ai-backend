# app/services/process_snapshot.py

from app.database.session import get_session
from app.database.repositories.snapshot_repo import SnapshotRepository
from app.database.repositories.page_repo import PageRepository
from app.database.repositories.competitor_repo import CompetitorRepository
from app.database.repositories.data_source_repo import DataSourceRepository
from app.scrapers.page_scraper import scrape_page
from app.services.process_diff import process_and_store_diff

import hashlib
from difflib import SequenceMatcher


# -----------------------------
# FAST HELPERS
# -----------------------------


def compute_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def quick_similarity(old: str, new: str, threshold: float = 0.98):
    """
    Fast similarity check on sample only.
    Avoid full-text O(n²) comparison.
    """
    sample_size = 8000  # limit comparison size
    old_sample = old[:sample_size]
    new_sample = new[:sample_size]

    ratio = SequenceMatcher(None, old_sample, new_sample).ratio()
    return ratio >= threshold


def is_change_significant(old: str, new: str, min_length_diff: int = 200):
    """
    Ignore very small length differences.
    """
    return abs(len(new) - len(old)) > min_length_diff


# -----------------------------
# CORE LOGIC
# -----------------------------


def save_snapshot(data_source_id: int):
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

        # -----------------------------
        # SCRAPE
        # -----------------------------
        scraped = scrape_page(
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

        # -----------------------------
        # FAST HASH CHECK (VERY IMPORTANT)
        # -----------------------------
        if last and last.content_hash == content_hash:
            print("ℹ️ Exact hash match — no change")
            return {"status": "unchanged"}

        # -----------------------------
        # SMART CHANGE FILTER
        # -----------------------------
        if last:

            # Skip if length change is tiny
            if not is_change_significant(last.content, content):
                print("ℹ️ Micro length change ignored")
                return {"status": "ignored_micro_change"}

            # Fast similarity check on sample only
            if quick_similarity(last.content, content):
                print("ℹ️ High similarity — ignored")
                return {"status": "ignored_small_change"}

        # -----------------------------
        # STORE SNAPSHOT
        # -----------------------------
        new_snapshot = SnapshotRepository.create(
            db=db,
            page=page,
            data_source_id=data_source.id,
            content=content,
            content_hash=content_hash,
        )

        print(f"📸 Snapshot stored: {new_snapshot.id}")

        # -----------------------------
        # DIFF + AI (non-blocking safe)
        # -----------------------------
        if last:
            try:
                diff_result = process_and_store_diff(
                    old_snapshot=last,
                    new_snapshot=new_snapshot,
                )
                print("🔍 Diff pipeline result:", diff_result)
            except Exception as e:
                print("⚠️ Diff/AI failed but snapshot stored:", e)

        return {"status": "snapshot_saved"}

    finally:
        db.close()


def process_snapshot(data_source_id: int):
    return save_snapshot(data_source_id)


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m app.services.process_snapshot <data_source_id>")
        sys.exit(1)

    data_source_id = int(sys.argv[1])
    result = save_snapshot(data_source_id=data_source_id)
    print(result)
