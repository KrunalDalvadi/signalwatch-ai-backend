from apscheduler.schedulers.background import BackgroundScheduler
from app.jobs.daily_crawl_runner import run_daily_crawl
from app.jobs.weekly_reports import run_weekly_reports


scheduler = BackgroundScheduler()


def start_scheduler():
    if scheduler.running:
        return

    # Daily crawl — runs every 60 minutes
    scheduler.add_job(
        run_daily_crawl,
        trigger="interval",
        minutes=60,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300,
        id="daily_crawl",
    )

    # FIX: Weekly report job — was commented out, now enabled
    scheduler.add_job(
        run_weekly_reports,
        trigger="interval",
        weeks=1,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=3600,
        id="weekly_reports",
    )

    scheduler.start()
    print("✅ Scheduler started safely")
