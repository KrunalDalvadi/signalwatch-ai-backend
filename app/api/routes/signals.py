# routes/signals.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.auth.context import CurrentContext
from app.database.session import get_session
from app.database.models.signal import Signal
from app.auth.dependencies import get_current_context
from app.database.models.user import User


router = APIRouter(prefix="/api/signals", tags=["signals"])


@router.get("")
def list_signals(
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_context),
):
    return (
        db.query(Signal)
        .filter(Signal.org_id == current_user.org_id)
        .order_by(Signal.created_at.desc())
        .all()
    )


@router.get("/unread-count")
def unread_count(
    db: Session = Depends(get_session),
    current_user: CurrentContext = Depends(get_current_context),
):
    count = (
        db.query(Signal)
        .filter(
            Signal.org_id == current_user.org_id,
            Signal.acknowledged == False,
        )
        .count()
    )
    return {"count": count}


@router.post("/{signal_id}/acknowledge")
def acknowledge_signal(
    signal_id: int,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_context),
):

    signal = (
        db.query(Signal)
        .filter(Signal.id == signal_id, Signal.org_id == current_user.org_id)
        .first()
    )

    if not signal:
        return {"error": "Signal not found"}

    signal.acknowledged = True
    db.commit()

    return {"status": "acknowledged"}


@router.post("/acknowledge-all")
def acknowledge_all(
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_context),
):

    db.query(Signal).filter(
        Signal.org_id == current_user.org_id, Signal.acknowledged == False
    ).update({"acknowledged": True})

    db.commit()

    return {"status": "all_acknowledged"}
