from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database.session import get_session
from app.database.models.project import Project
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext
from app.services.process_reachability import validate_reachable
from app.services.process_tags import normalize_tags

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("")
def create_project(
    name: str,
    domain: str,
    tags: str | None = None,
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    try:
        validate_reachable(f"https://{domain}")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Site not reachable"
        )

    project = Project(
        name=name,
        domain=domain,
        org_id=context.org_id,
        tags=normalize_tags(tags),
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("")
def list_projects(
    db: Session = Depends(get_session), current_user=Depends(get_current_context)
):
    return db.query(Project).filter(Project.org_id == current_user.org_id).all()


@router.get("/{project_id}/insights")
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
