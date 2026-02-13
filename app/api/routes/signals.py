# routes/signals.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_session
from app.database.models.signal import Signal

router = APIRouter(prefix="/api/signals", tags=["signals"])


@router.get("")
def list_signals(db: Session = Depends(get_session)):
    return db.query(Signal).order_by(Signal.created_at.desc()).all()


@router.post("/{signal_id}/acknowledge")
def acknowledge_signal(signal_id: int, db: Session = Depends(get_session)):
    signal = db.query(Signal).get(signal_id)
    if not signal:
        return {"error": "Signal not found"}

    signal.acknowledged = True
    db.commit()

    return {"status": "acknowledged"}
