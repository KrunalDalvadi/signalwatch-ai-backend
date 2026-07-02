# routes/signals.py
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.auth.context import CurrentContext
from app.database.session import get_session
from app.database.models.signal import Signal
from app.auth.dependencies import get_current_context
from app.database.models.user import User


router = APIRouter(prefix="/api/signals", tags=["signals"])


@router.get("")
def list_signals(
    limit: int = Query(20, le=100),
    severity: str | None = None,
    acknowledged: bool | None = None,
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    """List signals for the org, filterable by severity and acknowledgement."""
    query = db.query(Signal).filter(Signal.org_id == context.org_id)

    if severity:
        query = query.filter(Signal.severity == severity)

    if acknowledged is not None:
        query = query.filter(Signal.acknowledged == acknowledged)

    signals = query.order_by(Signal.created_at.desc()).limit(limit).all()

    return [
        {
            "id": s.id,
            "severity": s.severity,
            "title": s.title,
            "summary": s.summary,
            "acknowledged": s.acknowledged,
            "created_at": s.created_at,
            "insight_id": s.insight_id,
            "diff_id": s.diff_id,
        }
        for s in signals
    ]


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


@router.patch("/{signal_id}/acknowledge")
def acknowledge_signal(
    signal_id: int,
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    """Mark a signal as acknowledged."""
    signal = (
        db.query(Signal)
        .filter(Signal.id == signal_id, Signal.org_id == context.org_id)
        .first()
    )

    if not signal:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Signal not found")

    signal.acknowledged = True
    db.commit()

    return {"message": "Signal acknowledged", "id": signal_id}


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
