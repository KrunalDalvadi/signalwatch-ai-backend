from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_session
from app.database.models.report import Report

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/{org_id}")
def list_reports(org_id: int, db: Session = Depends(get_session)):
    return (
        db.query(Report)
        .filter(Report.org_id == org_id)
        .order_by(Report.created_at.desc())
        .all()
    )
