import datetime
from sqlalchemy.orm import Session
from app.database.models.organization import Organization
from app.database.session import SessionLocal
from app.database.models.data_source import DataSource
from app.services.process_snapshot import process_snapshot
from app.scrapers.page_scraper import close_browser
from app.database.models.project import Project


def run_daily_crawl():
    db: Session = SessionLocal()

    try:
        data_sources = (
            db.query(DataSource)
            .join(Project)
            .filter(DataSource.is_active == True)
            .all()
        )

        if not data_sources:
            print("⚠ No active data sources found.")
            return

        for ds in data_sources:
            print(
                f"🔎 Crawling Org {ds.project.org_id} | "
                f"DataSource {ds.id} - {ds.url}"
            )

            try:
                process_snapshot(data_source_id=ds.id)
            except Exception as e:
                print(f" Crawl failed for {ds.id}: {str(e)}")

        print("✅ Crawl cycle completed")

    finally:
        db.close()
        close_browser()
