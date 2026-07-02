from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database.models.organization import Organization
from app.database.session import get_session
from app.database.models.project import Project
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext
from app.services.process_snapshot import process_snapshot
from app.services.process_reachability import validate_reachable
from app.services.process_tags import normalize_tags

from datetime import datetime, timedelta
from sqlalchemy import func
from app.database.models.ai_insight import AIInsight
from app.database.models.diff import Diff
from app.database.models.data_source import DataSource
from app.database.models.snapshot import Snapshot
from app.services.plan_service import PLAN_LIMITS
from pydantic import BaseModel


class ProjectCreate(BaseModel):
    name: str
    domain: str
    tags: str | None = None


router = APIRouter(tags=["projects"])


@router.post("/projects")
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    org = db.query(Organization).filter_by(id=context.org_id).first()

    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    limit = PLAN_LIMITS[org.plan_type]["competitors"]

    current_count = db.query(Project).filter(Project.org_id == org.id).count()

    if current_count >= limit:
        raise HTTPException(
            status_code=403,
            detail="Competitor limit reached. Upgrade your plan.",
        )

    try:
        validate_reachable(f"https://{payload.domain}")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Site not reachable",
        )

    project = Project(
        name=payload.name,
        domain=payload.domain,
        org_id=context.org_id,
        tags=normalize_tags(payload.tags),
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    return project


@router.get("/projects")
def list_projects(
    db: Session = Depends(get_session), current_user=Depends(get_current_context)
):
    return db.query(Project).filter(Project.org_id == current_user.org_id).all()


@router.get("/projects/{project_id}/insights")
def project_insights(
    project_id: int,
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.org_id == context.org_id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    from app.database.models.ai_insight import AIInsight
    from app.database.models.diff import Diff
    from app.database.models.data_source import DataSource

    insights = (
        db.query(AIInsight)
        .join(Diff, AIInsight.diff_id == Diff.id)
        .join(DataSource, Diff.data_source_id == DataSource.id)
        .filter(DataSource.project_id == project_id)
        .order_by(AIInsight.created_at.desc())
        .all()
    )

    return insights


@router.get("/projects/{project_id}/overview")
def project_overview(
    project_id: int,
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.org_id == context.org_id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    seven_days_ago = datetime.utcnow() - timedelta(days=7)

    insights_query = (
        db.query(AIInsight)
        .join(Diff, AIInsight.diff_id == Diff.id)
        .join(DataSource, Diff.data_source_id == DataSource.id)
        .filter(DataSource.project_id == project_id)
    )

    insights = insights_query.order_by(AIInsight.created_at.desc()).all()

    recent_insights = insights_query.filter(
        AIInsight.created_at >= seven_days_ago
    ).all()

    total_signals = len(recent_insights)

    avg_score = (
        round(sum(i.urgency_score for i in insights) / len(insights), 2)
        if insights
        else 0
    )

    category_counts = {}
    for i in recent_insights:
        category_counts[i.category] = category_counts.get(i.category, 0) + 1

    timeline = (
        db.query(
            func.date(AIInsight.created_at),
            func.count(AIInsight.id),
        )
        .join(Diff, AIInsight.diff_id == Diff.id)
        .join(DataSource, Diff.data_source_id == DataSource.id)
        .filter(
            DataSource.project_id == project_id,
            AIInsight.created_at >= seven_days_ago,
        )
        .group_by(func.date(AIInsight.created_at))
        .all()
    )

    last_snapshot = (
        db.query(Snapshot)
        .join(DataSource)
        .filter(DataSource.project_id == project_id)
        .order_by(Snapshot.created_at.desc())
        .first()
    )

    data_sources = (
        db.query(DataSource).filter(DataSource.project_id == project_id).all()
    )

    # ✅ ADDED: Fetch the mapping between diffs and snapshots
    diff_ids = [i.diff_id for i in insights if i.diff_id]
    diff_mapping = {}
    if diff_ids:
        diffs = db.query(Diff).filter(Diff.id.in_(diff_ids)).all()
        diff_mapping = {d.id: d.new_snapshot_id for d in diffs}

    return {
        "header": {
            "name": project.name,
            "domain": project.domain,
            "last_crawled": last_snapshot.created_at if last_snapshot else None,
            "total_signals": total_signals,
            "avg_score": avg_score,
        },
        "feed": [
            {
                "id": i.id,
                "summary": i.summary,
                "category": i.category,
                "impact_level": i.impact_level,
                "urgency_score": i.urgency_score,
                "created_at": i.created_at,
                "snapshot_id": diff_mapping.get(
                    i.diff_id
                ),  # ✅ Pass exact snapshot ID to frontend
            }
            for i in insights
        ],
        "category_breakdown": category_counts,
        "timeline": [{"date": str(d), "count": c} for d, c in timeline],
        "data_sources": [
            {
                "id": ds.id,
                "url": ds.url,
                "is_active": ds.is_active,
                "created_at": ds.created_at,
            }
            for ds in data_sources
        ],
    }


@router.post("/projects/{project_id}/scan")
async def scan_project(
    project_id: int,
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.org_id == context.org_id)
        .first()
    )

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    data_sources = (
        db.query(DataSource)
        .filter(DataSource.project_id == project_id, DataSource.is_active == True)
        .all()
    )

    for ds in data_sources:
        try:
            await process_snapshot(data_source_id=ds.id)
        except Exception as e:
            print(f"Scan failed for {ds.url}: {e}")

    return {"message": "Scan completed"}


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(
    project_id: int,
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.org_id == context.org_id)
        .first()
    )

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Cascade-delete related data sources (and their snapshots/diffs/insights
    # if you don't have DB-level cascades set up)
    data_sources = (
        db.query(DataSource).filter(DataSource.project_id == project_id).all()
    )

    for ds in data_sources:
        # Delete insights → diffs → snapshots for this source
        diffs = db.query(Diff).filter(Diff.data_source_id == ds.id).all()
        for diff in diffs:
            db.query(AIInsight).filter(AIInsight.diff_id == diff.id).delete()
            db.query(Snapshot).filter(Snapshot.id == diff.new_snapshot_id).delete(
                synchronize_session=False
            )
            db.query(Snapshot).filter(Snapshot.id == diff.old_snapshot_id).delete(
                synchronize_session=False
            )
        db.query(Diff).filter(Diff.data_source_id == ds.id).delete()
        db.delete(ds)

    db.delete(project)
    db.commit()

    return  # 204 No Content
