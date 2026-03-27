# notification_service.py
from sqlalchemy.orm import Session
from datetime import datetime
from app.database.models.notification import Notification
from app.services.email_service import send_email

# ALLOWED_SEVERITIES = {"high", "critical"}
ALLOWED_SEVERITIES = {"low", "medium", "high", "critical"}


def notify_on_signal(db: Session, signal, recipient_email: str):
    if signal.severity not in ALLOWED_SEVERITIES:
        return None

    notification = Notification(
        signal_id=signal.id,
        channel="email",
        recipient=recipient_email,
        status="pending",
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)

    try:
        subject = f"[{signal.severity.upper()}] SignalWatch AI Alert"
        body = f"""SignalWatch AI detected a new competitor change.

Severity: {signal.severity.upper()}

Title:
{signal.title}

Summary:
{signal.summary}

Please log in to SignalWatch AI for full details.
"""

        send_email(recipient_email, subject, body, is_html=False)

        notification.status = "sent"
        notification.sent_at = datetime.utcnow()

    except Exception as e:
        notification.status = "failed"
        notification.error_message = str(e)

    db.commit()
    return notification
