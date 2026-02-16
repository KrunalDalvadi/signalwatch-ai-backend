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


SEVERITY_ORDER = {
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}


def generate_signal(
    db,
    insight,
    org_id: int,
    page_url: str | None = None,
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

        if alert.alert_type == "pricing" and insight.category != "pricing":
            continue

        if alert.alert_type == "feature" and insight.category != "features":
            continue

        if alert.alert_type == "messaging" and insight.category != "messaging":
            continue

        if alert.alert_type == "page":
            if not page_url or alert.page_url not in page_url:
                continue

        if SEVERITY_ORDER[severity] < SEVERITY_ORDER.get(alert.min_severity, 2):
            continue

        if alert.recipient_email:
            notify_on_signal(db, signal, alert.recipient_email)

    return signal
