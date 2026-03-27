from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_session
from app.database.models.notification import Notification
from app.database.models.signal import Signal
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


# FIX: now requires auth and filters by org via signal join
# previously returned ALL notifications for ALL orgs — complete data leak
@router.get("")
def list_notifications(
    db: Session = Depends(get_session),
    current_user: CurrentContext = Depends(get_current_context),
):
    return (
        db.query(Notification)
        .join(Signal, Signal.id == Notification.signal_id)
        .filter(Signal.org_id == current_user.org_id)
        .order_by(Notification.created_at.desc())
        .all()
    )


@router.get("/status")
def notification_status(
    db: Session = Depends(get_session),
    current_user: CurrentContext = Depends(get_current_context),
):
    return (
        db.query(Notification)
        .join(Signal, Signal.id == Notification.signal_id)
        .filter(Signal.org_id == current_user.org_id)
        .all()
    )
