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
