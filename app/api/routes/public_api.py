from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.database.models.project import Project
from app.database.models.organization import Organization
from app.auth.api_key_auth import get_org_from_api_key

router = APIRouter(prefix="/public", tags=["Public API"])


@router.get("/projects")
def get_projects(
    org: Organization = Depends(get_org_from_api_key),
    db: Session = Depends(get_session),
):

    projects = db.query(Project).filter(Project.org_id == org.id).all()

    return [{"id": p.id, "name": p.name, "domain": p.domain} for p in projects]
