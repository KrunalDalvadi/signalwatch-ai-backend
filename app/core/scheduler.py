from apscheduler.schedulers.background import BackgroundScheduler
from app.jobs.daily_crawl_runner import run_daily_crawl
from app.jobs.weekly_reports import run_weekly_reports


scheduler = BackgroundScheduler()


def start_scheduler():
    if scheduler.running:
        return

    scheduler.add_job(
        run_daily_crawl,
        # run_weekly_reports,
        trigger="interval",
        minutes=60,
        # weeks=1,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300,
    )

    scheduler.start()
    print("✅ Scheduler started safely")
