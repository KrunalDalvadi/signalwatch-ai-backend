from app.database.session import get_session
from app.database.repositories.snapshot_repo import SnapshotRepository
from app.scrapers.page_scraper import scrape_page
from app.services.process_diff import process_and_store_diff
import hashlib


def compute_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def save_snapshot(url: str) -> dict:
    db = get_session()
    try:
        scraped = scrape_page(url)
        content = scraped["content"]
        content_hash = compute_hash(content)

        last = SnapshotRepository.get_latest_by_url(db, url)

        if last is None:
            SnapshotRepository.create(db, url, content, content_hash)
            return {"status": "first_snapshot"}

        if last.content_hash == content_hash:
            return {"status": "unchanged"}

        # 🔥 CREATE new snapshot AND KEEP REFERENCE
        new_snapshot = SnapshotRepository.create(db, url, content, content_hash)

        # 🔥 CONNECT SNAPSHOT → DIFF
        process_and_store_diff(
            old_snapshot=last,
            new_snapshot=new_snapshot,
        )

        return {"status": "changed"}

    finally:
        db.close()


if __name__ == "__main__":
    result = save_snapshot("https://stripe.com/pricing")
    print(result)
