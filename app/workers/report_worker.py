import json
import time
from collections import Counter
from app.core.redis_client import redis_client
from app.database.session import SessionLocal

from app.database.models.report import Report
from app.database.models.ai_insight import AIInsight
from app.database.models.organization import Organization
from app.database.models.data_source import DataSource
from app.database.models.project import Project
from app.database.models.snapshot import Snapshot
from app.database.models.page import Page
from app.services.pdf_service import generate_weekly_pdf

# ✅ ADDED: We need to import User and send_email
from app.database.models.user import User
from app.services.email_service import send_email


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

                # ✅ ADDED: Fetch users in this org and send them the PDF email
                users = db.query(User).filter(User.org_id == org_id).all()
                if users:
                    subject = "📊 Your Competitive Intelligence Report"
                    body = f"""
SignalWatch AI Report Generated:

Total Changes: {total_changes}
High Severity: {high_severity_count}
Pricing Changes: {report.pricing_changes}
Feature Changes: {report.feature_changes}

Please see attached PDF for the full breakdown.
"""
                    for user in users:
                        try:
                            send_email(
                                user.email, subject, body, attachment_path=pdf_path
                            )
                            print(f"✅ Email sent to {user.email}")
                        except Exception as e:
                            print(f"❌ Email failed for {user.email}: {e}")

            except Exception as e:
                print("Worker Error:", str(e))
                db.rollback()  # ✅ ADDED: Rollback the failed transaction so the DB doesn't freeze
                db.query(Report).filter(Report.id == report_id).update(
                    {"status": "failed"}
                )
                db.commit()

            db.close()

        time.sleep(1)


if __name__ == "__main__":
    start_worker()
