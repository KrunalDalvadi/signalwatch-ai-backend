from app.database.models.signal import Signal
from sqlalchemy.orm import Session
from app.services.notification_service import notify_on_signal

IMPORTANT_CATEGORIES = {"pricing", "security", "auth", "legal"}


def should_create_signal(insight) -> bool:
    if insight.urgency_score >= 0.75:
        return True
    if insight.impact_level in ("high", "critical"):
        return True
    if insight.category in IMPORTANT_CATEGORIES:
        return True
    if insight.change_type == "breaking":
        return True
    return False


def calculate_severity(insight) -> str:
    if insight.urgency_score >= 0.9:
        return "critical"
    if insight.impact_level == "high":
        return "high"
    return "medium"


def generate_signal(db: Session, insight, recipient_email: str | None = None):
    if not should_create_signal(insight):
        return None

    severity = calculate_severity(insight)

    signal = Signal(
        insight_id=insight.id,
        diff_id=insight.diff_id,
        severity=severity,
        title=f"{severity.upper()} change detected",
        summary=insight.summary,
    )

    db.add(signal)
    db.commit()
    db.refresh(signal)

    if recipient_email:
        notify_on_signal(db, signal, recipient_email)

    return signal
