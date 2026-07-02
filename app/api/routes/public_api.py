# app/api/routes/public_api.py
"""
Public REST API — authenticated via X-Api-Key header.
Spec: Agency plan — external integrations can pull insights, signals, reports.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.database.models.project import Project
from app.database.models.organization import Organization
from app.database.models.ai_insight import AIInsight
from app.database.models.signal import Signal
from app.database.models.report import Report
from app.auth.api_key_auth import get_org_from_api_key

router = APIRouter(prefix="/public", tags=["Public API"])


@router.get("/projects")
def get_projects(
    org: Organization = Depends(get_org_from_api_key),
    db: Session = Depends(get_session),
):
    """List all competitor projects for the authenticated org."""
    projects = db.query(Project).filter(Project.org_id == org.id).all()
    return [{"id": p.id, "name": p.name, "domain": p.domain} for p in projects]


@router.get("/insights")
def get_insights(
    limit: int = Query(20, le=100),
    min_urgency: int = Query(1, ge=1, le=5),
    org: Organization = Depends(get_org_from_api_key),
    db: Session = Depends(get_session),
):
    """Return recent AI insights for the org — for external integrations."""
    insights = (
        db.query(AIInsight)
        .filter(
            AIInsight.org_id == org.id,
            AIInsight.urgency_score >= min_urgency,
        )
        .order_by(AIInsight.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": i.id,
            "summary": i.summary,
            "category": i.category,
            "change_type": i.change_type,
            "impact_level": i.impact_level,
            "urgency_score": i.urgency_score,
            "strategic_implication": i.strategic_implication,
            "confidence": i.confidence,
            "created_at": i.created_at,
        }
        for i in insights
    ]


@router.get("/signals")
def get_signals(
    limit: int = Query(20, le=100),
    org: Organization = Depends(get_org_from_api_key),
    db: Session = Depends(get_session),
):
    """Return recent signals for the org."""
    signals = (
        db.query(Signal)
        .filter(Signal.org_id == org.id)
        .order_by(Signal.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": s.id,
            "severity": s.severity,
            "title": s.title,
            "summary": s.summary,
            "acknowledged": s.acknowledged,
            "created_at": s.created_at,
        }
        for s in signals
    ]


@router.get("/reports")
def get_reports(
    org: Organization = Depends(get_org_from_api_key),
    db: Session = Depends(get_session),
):
    """Return report summaries for the org."""
    reports = (
        db.query(Report)
        .filter(Report.org_id == org.id)
        .order_by(Report.created_at.desc())
        .limit(10)
        .all()
    )
    return [
        {
            "id": r.id,
            "period_start": r.period_start,
            "period_end": r.period_end,
            "total_changes": r.total_changes,
            "high_severity_count": r.high_severity_count,
            "pricing_changes": r.pricing_changes,
            "feature_changes": r.feature_changes,
            "messaging_changes": r.messaging_changes,
            "status": r.status,
            "created_at": r.created_at,
        }
        for r in reports
    ]
