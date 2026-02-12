from apscheduler.schedulers.background import BackgroundScheduler
from app.jobs.crawl_runner import run_daily_crawl

scheduler = BackgroundScheduler()


def start_scheduler():
    if scheduler.running:
        return

    scheduler.add_job(
        run_daily_crawl,
        trigger="interval",
        minutes=10,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300,
    )

    scheduler.start()
    print("✅ Scheduler started safely")
