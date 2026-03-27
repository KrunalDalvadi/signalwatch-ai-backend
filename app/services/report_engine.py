from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from collections import Counter
from app.database.models.ai_insight import AIInsight
from app.database.models.user import User
from app.database.models.report import Report
from app.services.email_service import send_email
from app.services.pdf_service import generate_weekly_pdf


def generate_weekly_report(db: Session, org_id: int):

    period_end = datetime.utcnow()
    period_start = period_end - timedelta(days=7)

    insights = (
        db.query(AIInsight)
        .filter(
            AIInsight.org_id == org_id,
            AIInsight.created_at >= period_start,
        )
        .all()
    )

    if not insights:
        return None

    total_changes = len(insights)

    high_severity_count = sum(
        1 for i in insights if i.impact_level in ["high"] or i.urgency_score >= 4
    )

    category_counts = Counter(i.category for i in insights)

    pricing_changes = category_counts.get("pricing", 0)
    feature_changes = category_counts.get("features", 0)
    messaging_changes = category_counts.get("messaging", 0)

    report = Report(
        org_id=org_id,
        period_start=period_start,
        period_end=period_end,
        total_changes=total_changes,
        high_severity_count=high_severity_count,
        pricing_changes=pricing_changes,
        feature_changes=feature_changes,
        messaging_changes=messaging_changes,
    )

    db.add(report)
    db.commit()
    db.refresh(report)

    try:
        pdf_path = generate_weekly_pdf(report, insights)
        report.pdf_path = pdf_path
        db.commit()
    except Exception as e:
        print(f"❌ PDF generation failed: {e}")
        pdf_path = None

    users = db.query(User).filter(User.org_id == org_id).all()

    print(f"👥 Found {len(users)} users for org {org_id}")

    if not users:
        print("❌ No users found for weekly email.")
        return report

    subject = "📊 Weekly Competitive Intelligence Report"
    body = f"""
Weekly Summary:

Total Changes: {total_changes}
High Severity: {high_severity_count}
Pricing Changes: {pricing_changes}
Feature Changes: {feature_changes}
Messaging Changes: {messaging_changes}

Please see attached PDF for full breakdown.
"""

    for user in users:
        print(f"📧 Sending weekly report to {user.email}")
        try:
            send_email(
                user.email,
                subject,
                body,
                attachment_path=pdf_path,
            )
            print(f"✅ Weekly email sent to {user.email}")
        except Exception as e:
            print(f"❌ Weekly email failed for {user.email}: {e}")

    return report
