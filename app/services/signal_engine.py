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

SEVERITY_EMOJI = {
    "low": "🟡",
    "medium": "🟠",
    "high": "🔴",
    "critical": "🚨",
}

CATEGORY_LABEL = {
    "pricing": "Pricing Change",
    "features": "Feature Change",
    "messaging": "Messaging Shift",
    "integration": "Integration Update",
    "policy": "Policy Update",
    "other": "Page Update",
}

CHANGE_TYPE_LABEL = {
    "added": "Added",
    "removed": "Removed",
    "modified": "Modified",
}


def build_signal_title(insight, page_url: str | None) -> str:
    emoji = SEVERITY_EMOJI.get(calculate_severity(insight), "🟡")
    category_label = CATEGORY_LABEL.get(insight.category, "Page Update")
    change_label = CHANGE_TYPE_LABEL.get(insight.change_type, "Modified")

    domain = "competitor"
    if page_url:
        try:
            from urllib.parse import urlparse

            parsed = urlparse(page_url)
            domain = parsed.netloc.replace("www.", "")
        except Exception:
            domain = page_url[:30]

    return f"{emoji} [{domain}] {category_label} — {change_label}"


def generate_signal(
    db,
    insight,
    org_id: int,
    page_url: str | None = None,
    competitor_id: int | None = None,
):
    severity = calculate_severity(insight)
    title = build_signal_title(insight, page_url)

    signal = Signal(
        org_id=org_id,
        insight_id=insight.id,
        diff_id=insight.diff_id,
        severity=severity,
        title=title,
        summary=insight.summary,
    )

    db.add(signal)
    db.commit()
    db.refresh(signal)

    print(
        f"🚨 Signal created: {title} | severity={severity} | urgency={insight.urgency_score}"
    )

    alerts = AlertRepository.get_active_by_org(db, org_id)
    print(f"📣 Active alerts for org {org_id}: {len(alerts)}")

    for alert in alerts:
        print(
            f"Checking alert id={alert.id} type={alert.alert_type} "
            f"min_severity={alert.min_severity} recipient={alert.recipient_email}"
        )

        if alert.alert_type == "pricing" and insight.category != "pricing":
            print("↪ skipped: category mismatch pricing")
            continue

        if alert.alert_type == "feature" and insight.category != "features":
            print("↪ skipped: category mismatch feature/features")
            continue

        if alert.alert_type == "messaging" and insight.category != "messaging":
            print(f"↪ skipped: category mismatch (alert={alert.id})")
            continue
        # competitor-level filtering
        if alert.competitor_id:
            if competitor_id != alert.competitor_id:
                print(f"↪ skipped: competitor mismatch (alert={alert.id})")
                continue

        if alert.alert_type == "page":
            # If user specified page_url → strict match
            if alert.page_url:
                if not page_url or alert.page_url not in page_url:
                    print("↪ skipped: page URL mismatch")
                    continue
        # If no page_url → treat as ANY page (important SaaS behavior)

        alert_min = SEVERITY_ORDER.get(alert.min_severity, 1)
        signal_level = SEVERITY_ORDER.get(severity, 1)

        if signal_level < alert_min:
            print(f"↪ skipped: severity too low (alert={alert.id})")
            continue

        if alert.recipient_email:
            print(f"📧 Sending notification to {alert.recipient_email}")
            notify_on_signal(db, signal, alert.recipient_email)
        else:
            print("↪ skipped: no recipient_email")

    return signal
