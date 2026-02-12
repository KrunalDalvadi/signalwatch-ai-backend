import datetime
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.database.models.data_source import DataSource
from app.services.process_snapshot import process_snapshot
from app.scrapers.page_scraper import close_browser


def run_daily_crawl():
    # print("🕒 Crawl started at:", datetime.utcnow())
    db: Session = SessionLocal()

    try:
        data_sources = db.query(DataSource).filter(DataSource.is_active == True).all()

        for ds in data_sources:
            print(f" Crawling DataSource {ds.id} - {ds.url}")

            try:
                process_snapshot(data_source_id=ds.id)
            except Exception as e:
                print(f" Crawl failed for {ds.id}: {str(e)}")
        print("✅ Crawl cycle completed")

    finally:
        db.close()
        close_browser()
