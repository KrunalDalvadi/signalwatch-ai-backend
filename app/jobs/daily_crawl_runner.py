# app/jobs/daily_crawl_runner.py

import asyncio
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.database.models.data_source import DataSource
from app.database.models.project import Project
from app.services.process_snapshot import process_snapshot


async def run_daily_crawl():
    db: Session = SessionLocal()

    try:
        data_sources = (
            db.query(DataSource)
            .join(Project)
            .filter(DataSource.is_active == True)
            .all()
        )

        if not data_sources:
            print("No active data sources found.")
            return

        for ds in data_sources:
            print(f"Crawling Org {ds.project.org_id} | DataSource {ds.id} - {ds.url}")
            try:
                await process_snapshot(data_source_id=ds.id)
            except Exception as e:
                print(f"Scan failed for {ds.url}: {e}")

        print("Crawl cycle completed")

    finally:
        db.close()
        # ✅ Don't call close_browser() here — browser is shared and reused across requests
