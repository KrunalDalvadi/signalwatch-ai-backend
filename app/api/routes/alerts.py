from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.models.competitor import Competitor
from app.database.models.user import User
from app.database.session import get_session
from app.database.models.alert import Alert
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext
from app.schemas.alert import AlertCreate
from app.services.notification_service import notify_on_signal
from app.database.models.organization import Organization
from app.services.plan_service import can_use_alerts

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.post("")
def create_alert(
    payload: AlertCreate,
    db: Session = Depends(get_session),
    current_user: CurrentContext = Depends(get_current_context),
):
    org = db.query(Organization).filter(Organization.id == current_user.org_id).first()
    if not org or not can_use_alerts(org.plan_type):
        raise HTTPException(
            status_code=403,
            detail="Alerts are only available on Pro and Agency plans. Please upgrade.",
        )

    user = db.query(User).filter(User.id == current_user.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if payload.competitor_id:
        competitor = (
            db.query(Competitor)
            .filter(
                Competitor.id == payload.competitor_id,
                Competitor.org_id == current_user.org_id,
            )
            .first()
        )

        if not competitor:
            raise HTTPException(
                status_code=400,
                detail="Invalid competitor selected",
            )

    # Create alert safely
    alert = Alert(
        org_id=current_user.org_id,
        competitor_id=payload.competitor_id,
        alert_type=payload.alert_type,
        min_severity=payload.min_severity,
        recipient_email=user.email,
        page_url=payload.page_url,
        is_active=True,
    )

    db.add(alert)
    db.commit()
    db.refresh(alert)

    return alert


@router.get("")
def list_alerts(
    db: Session = Depends(get_session),
    current_user: CurrentContext = Depends(get_current_context),
):
    return db.query(Alert).filter(Alert.org_id == current_user.org_id).all()


@router.patch("/{alert_id}/toggle")
def toggle_alert(
    alert_id: int,
    db: Session = Depends(get_session),
    current_user: CurrentContext = Depends(get_current_context),
):
    alert = (
        db.query(Alert)
        .filter(Alert.id == alert_id, Alert.org_id == current_user.org_id)
        .first()
    )
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.is_active = not alert.is_active
    db.commit()

    return {"status": "updated", "is_active": alert.is_active}


@router.delete("/{alert_id}")
def delete_alert(
    alert_id: int,
    db: Session = Depends(get_session),
    current_user: CurrentContext = Depends(get_current_context),
):
    alert = (
        db.query(Alert)
        .filter(Alert.id == alert_id, Alert.org_id == current_user.org_id)
        .first()
    )
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    db.delete(alert)
    db.commit()

    return {"status": "deleted"}


@router.post("/test")
def test_alert(
    db: Session = Depends(get_session),
    current_user: CurrentContext = Depends(get_current_context),
):
    """
    Simulates a signal to test alert delivery.
    """

    class DummySignal:
        id = 9999
        severity = "medium"
        summary = "Test alert: competitor made a feature update"
        title = "🧪 Test Signal"
        competitor_id = None  # treat as global

    alerts = (
        db.query(Alert)
        .filter(Alert.org_id == current_user.org_id, Alert.is_active == True)
        .all()
    )

    results = []

    for alert in alerts:
        reason = None

        # Severity check
        SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}
        if SEVERITY_ORDER["medium"] < SEVERITY_ORDER.get(alert.min_severity, 1):
            reason = "severity too low"

        # Competitor check
        if alert.competitor_id:
            reason = "competitor mismatch"

        if reason:
            results.append(
                {"alert_id": alert.id, "status": "skipped", "reason": reason}
            )
            continue

        try:
            notify_on_signal(db, DummySignal, alert.recipient_email)
            results.append({"alert_id": alert.id, "status": "sent"})
        except Exception as e:
            results.append({"alert_id": alert.id, "status": "failed", "error": str(e)})

    return {"results": results}
