from sqlalchemy.orm import Session
from app.database.models.signal import Signal
from app.database.repositories.alert_repo import AlertRepository
from app.services.notification_service import notify_on_signal


def calculate_severity(insight) -> str:
    if insight.urgency_score >= 4:
        return "critical"
    if insight.impact_level == "high":
        return "high"
    if insight.impact_level == "medium":
        return "medium"
    return "low"


def matches_alert_rule(alert, insight, page_url: str | None) -> bool:
    if alert.alert_type == "pricing" and insight.category == "pricing":
        return True

    if alert.alert_type == "feature" and insight.category == "features":
        return True

    if alert.alert_type == "messaging" and insight.category == "messaging":
        return True

    if alert.alert_type == "page" and page_url:
        return alert.page_url in page_url

    return False


def generate_signal(
    db: Session,
    insight,
    org_id: int,
    page_url: str | None = None,
    recipient_email: str | None = None,
):

    severity = calculate_severity(insight)

    signal = Signal(
        org_id=org_id,
        insight_id=insight.id,
        diff_id=insight.diff_id,
        severity=severity,
        title=f"{severity.upper()} change detected",
        summary=insight.summary,
    )

    db.add(signal)
    db.commit()
    db.refresh(signal)

    alerts = AlertRepository.get_active_by_org(db, org_id)

    for alert in alerts:
        if matches_alert_rule(alert, insight, page_url):
            if recipient_email:
                notify_on_signal(db, signal, recipient_email)

    return signal
