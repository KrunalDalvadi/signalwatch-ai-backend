from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_session
from app.database.models.alert import Alert

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.post("")
def create_alert(
    org_id: int,
    alert_type: str,
    recipient_email: str,
    min_severity: str = "medium",
    category: str | None = None,
    page_url: str | None = None,
    db: Session = Depends(get_session),
):
    alert = Alert(
        org_id=org_id,
        alert_type=alert_type,
        category=category,
        min_severity=min_severity,
        recipient_email=recipient_email,
        page_url=page_url,
        is_active=True,
    )

    db.add(alert)
    db.commit()
    db.refresh(alert)

    return alert


@router.get("/{org_id}")
def list_alerts(org_id: int, db: Session = Depends(get_session)):
    return db.query(Alert).filter(Alert.org_id == org_id).all()


@router.patch("/{alert_id}/toggle")
def toggle_alert(alert_id: int, db: Session = Depends(get_session)):
    alert = db.query(Alert).get(alert_id)
    if not alert:
        return {"error": "Alert not found"}

    alert.is_active = not alert.is_active
    db.commit()

    return {"status": "updated", "is_active": alert.is_active}


@router.delete("/{alert_id}")
def delete_alert(alert_id: int, db: Session = Depends(get_session)):
    alert = db.query(Alert).get(alert_id)
    if not alert:
        return {"error": "Alert not found"}

    db.delete(alert)
    db.commit()

    return {"status": "deleted"}
