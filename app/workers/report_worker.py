import json
import time
from collections import Counter
from app.core.redis_client import redis_client
from app.database.session import SessionLocal
from app.database.models.ai_insight import AIInsight
from app.database.models.report import Report
from app.services.pdf_service import generate_weekly_pdf


def start_worker():
    print("🚀 Report Worker Started")

    while True:
        job = redis_client.blpop("report_queue", timeout=5)

        if job:
            data = json.loads(job[1])
            report_id = data["report_id"]
            org_id = data["org_id"]

            print("Processing report:", report_id)

            db = SessionLocal()

            try:
                report = db.query(Report).filter(Report.id == report_id).first()

                period_start = report.period_start
                period_end = report.period_end

                insights = (
                    db.query(AIInsight)
                    .filter(
                        AIInsight.org_id == org_id,
                        AIInsight.created_at >= period_start,
                        AIInsight.created_at <= period_end,
                    )
                    .all()
                )

                total_changes = len(insights)

                high_severity_count = sum(
                    1
                    for i in insights
                    if i.impact_level == "high" or i.urgency_score >= 4
                )

                category_counts = Counter(i.category for i in insights)

                report.total_changes = total_changes
                report.high_severity_count = high_severity_count
                report.pricing_changes = category_counts.get("pricing", 0)
                report.feature_changes = category_counts.get("features", 0)
                report.messaging_changes = category_counts.get("messaging", 0)

                pdf_path = generate_weekly_pdf(report, insights)
                report.pdf_path = pdf_path
                report.status = "ready"

                db.commit()

                print("Report completed:", report_id)

            except Exception as e:
                print("Worker Error:", str(e))
                db.query(Report).filter(Report.id == report_id).update(
                    {"status": "failed"}
                )
                db.commit()

            db.close()

        time.sleep(1)


if __name__ == "__main__":
    start_worker()
