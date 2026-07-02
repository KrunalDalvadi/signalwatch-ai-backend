from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.models.organization import Organization
from app.database.session import get_session
from app.database.models.report import Report
from app.auth.dependencies import get_current_context
from app.database.models.user import User
from app.services.plan_service import can_export
from app.services.report_engine import generate_weekly_report
from fastapi.responses import FileResponse
import os
from datetime import datetime, timedelta
from app.core.redis_client import redis_client
import json

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/")
def list_reports(
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_context),
):
    return (
        db.query(Report)
        .filter(Report.org_id == current_user.org_id)
        .order_by(Report.created_at.desc())
        .all()
    )


@router.post("/generate")
def queue_report(
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_context),
):
    period_end = datetime.utcnow()
    period_start = period_end - timedelta(days=7)

    report = Report(
        org_id=current_user.org_id,
        period_start=period_start,
        period_end=period_end,
        total_changes=0,
        high_severity_count=0,
        pricing_changes=0,
        feature_changes=0,
        messaging_changes=0,
        status="processing",
    )

    db.add(report)
    db.commit()
    db.refresh(report)

    try:
        redis_client.rpush(
            "report_queue",
            json.dumps({"report_id": report.id, "org_id": current_user.org_id}),
        )
    except Exception as e:
        print(f"❌ Redis push failed: {e}")
        report.status = "failed"
        db.commit()
        return {"error": "Report queue unavailable", "report_id": report.id}

    return report


@router.get("/{report_id}/download")
def download_report(
    report_id: int,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_context),
):
    # ✅ SPEC 11 FIX: Check if the user's plan allows PDF exports
    org = db.query(Organization).filter(Organization.id == current_user.org_id).first()
    if not org or not can_export(org.plan_type):
        raise HTTPException(
            status_code=403,
            detail="PDF exports are only available on Pro and Agency plans.",
        )

    report = (
        db.query(Report)
        .filter(Report.id == report_id, Report.org_id == current_user.org_id)
        .first()
    )

    if not report or not report.pdf_path:
        raise HTTPException(status_code=404, detail="Report not found")

    if not os.path.exists(report.pdf_path):
        raise HTTPException(status_code=404, detail="PDF file not found on disk")

    return FileResponse(
        report.pdf_path,
        media_type="application/pdf",
        filename=os.path.basename(report.pdf_path),
    )
