# app/services/process_snapshot.py
from app.database.session import get_session
from app.database.repositories.snapshot_repo import SnapshotRepository
from app.database.repositories.page_repo import PageRepository
from app.database.repositories.competitor_repo import CompetitorRepository
from app.scrapers.page_scraper import scrape_page
from app.services.process_diff import process_and_store_diff
from app.database.repositories.organization_repo import OrganizationRepository
import hashlib
from datetime import datetime


def compute_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def save_snapshot(url: str, org_name: str):
    db = get_session()
    try:
        # 1️⃣ organization MUST exist
        org = OrganizationRepository.get_or_create(
            db=db,
            name=org_name,
        )

        # 2️⃣ competitor depends on org
        competitor = CompetitorRepository.get_or_create(
            db=db,
            org_id=org.id,
            domain="stripe.com",
        )

        # 3️⃣ page depends on competitor
        page = PageRepository.get_or_create(
            db=db,
            competitor_id=competitor.id,
            url=url,
        )

        # 4️⃣ scrape + snapshot
        scraped = scrape_page(url)
        content = scraped["content"]
        content += f"\n\n<!-- test-run {datetime.utcnow()} -->"
        content_hash = compute_hash(content)

        last = SnapshotRepository.get_latest_by_page(db, page.id)

        if last and last.content_hash == content_hash:
            print("ℹ️ No content change detected")
            return {"status": "unchanged"}

        new_snapshot = SnapshotRepository.create(
            db=db,
            page=page,
            content=content,
            content_hash=content_hash,
        )
        print(f"📸 Snapshot stored: {new_snapshot.id}")

        if last:
            diff_result = process_and_store_diff(
                old_snapshot=last, new_snapshot=new_snapshot
            )
            print("🔍 Diff pipeline result:", diff_result)

        return {"status": "snapshot_saved"}

    finally:
        db.close()


if __name__ == "__main__":
    result = save_snapshot(
        url="https://stripe.com/pricing",
        org_name="My Company",
    )
    print(result)
