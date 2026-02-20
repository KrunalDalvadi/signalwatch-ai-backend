from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.session import get_session
from app.database.models.data_source import DataSource
from app.database.models.project import Project
from app.auth.dependencies import get_current_context


router = APIRouter(prefix="/data-sources", tags=["data-sources"])


@router.post("")
def create_data_source(
    project_id: int,
    url: str,
    db: Session = Depends(get_session),
    current_user=Depends(get_current_context),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.org_id == current_user.org_id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    ds = DataSource(project_id=project_id, url=url)
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return ds


@router.get("")
def list_data_sources(
    db: Session = Depends(get_session),
    current_user=Depends(get_current_context),
):
    return (
        db.query(DataSource)
        .join(Project)
        .filter(Project.org_id == current_user.org_id)
        .all()
    )
