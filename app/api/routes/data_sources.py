from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.session import get_session
from app.database.models.data_source import DataSource
from app.database.models.project import Project
from app.auth.dependencies import get_current_context
from app.services.process_reachability import validate_reachable
from app.services.process_snapshot import process_snapshot

router = APIRouter(prefix="/data-sources", tags=["data-sources"])


@router.post("")
def create_data_source(
    project_id: int,
    url: str,
    type: str = "page",
    frequency: str = "daily",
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

    # ✅ NEW: Validate URL reachability (SPEC REQUIREMENT)
    try:
        validate_reachable(url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"URL not reachable: {str(e)}")

    ds = DataSource(
        project_id=project_id,
        url=url,
        type=type,
        frequency=frequency,
        last_status="idle",
    )

    db.add(ds)
    db.commit()
    db.refresh(ds)

    return ds


@router.get("")
def list_data_sources(
    project_id: int,
    db: Session = Depends(get_session),
    current_user=Depends(get_current_context),
):
    return (
        db.query(DataSource)
        .join(Project)
        .filter(
            Project.org_id == current_user.org_id, DataSource.project_id == project_id
        )
        .all()
    )


@router.patch("/{id}")
def update_data_source(
    id: int,
    is_active: bool,
    db: Session = Depends(get_session),
    current_user=Depends(get_current_context),
):
    ds = (
        db.query(DataSource)
        .join(Project)
        .filter(DataSource.id == id, Project.org_id == current_user.org_id)
        .first()
    )

    if not ds:
        raise HTTPException(404, "Not found")

    ds.is_active = is_active
    db.commit()
    db.refresh(ds)
    return ds


@router.delete("/{id}")
def delete_data_source(
    id: int,
    db: Session = Depends(get_session),
    current_user=Depends(get_current_context),
):
    ds = (
        db.query(DataSource)
        .join(Project)
        .filter(DataSource.id == id, Project.org_id == current_user.org_id)
        .first()
    )

    if not ds:
        raise HTTPException(404, "Not found")

    db.delete(ds)
    db.commit()
    return {"success": True}


@router.post("/{id}/scan")
async def scan_data_source(
    id: int,
    db: Session = Depends(get_session),
    current_user=Depends(get_current_context),
):
    ds = (
        db.query(DataSource)
        .join(Project)
        .filter(DataSource.id == id, Project.org_id == current_user.org_id)
        .first()
    )

    if not ds:
        raise HTTPException(404, "Not found")

    try:
        ds.last_status = "crawling"
        db.commit()

        print(f"Manual scan triggered for {ds.url}")

        await process_snapshot(data_source_id=ds.id)  # ← await added

        ds.last_status = "success"
        ds.last_crawled_at = datetime.utcnow()
        ds.error_message = None

    except Exception as e:
        print(f"Manual scan failed: {e}")
        ds.last_status = "failed"
        ds.error_message = str(e)

    db.commit()
    return {"status": ds.last_status}
