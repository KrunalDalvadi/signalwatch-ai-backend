# app/api/routes/snapshots.py

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.database.models.snapshot import Snapshot
from app.database.models.data_source import DataSource
from app.database.models.project import Project
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext

router = APIRouter(prefix="/api/snapshots", tags=["snapshots"])


# ✅ FIX 1: Changed from "/snapshots" to "" to avoid /api/snapshots/snapshots
@router.get("")
def list_snapshots(
    url: str | None = None,
    data_source_id: int | None = None,  # ✅ FIX 2: Added data_source_id parameter
    limit: int = Query(20, le=100),
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),  # ✅ auth required
):
    """
    List snapshots for the authenticated org only.
    Optionally filter by URL or data_source_id. Never returns another org's data.
    """
    query = (
        db.query(Snapshot)
        .join(DataSource, DataSource.id == Snapshot.data_source_id)
        .join(Project, Project.id == DataSource.project_id)
        .filter(Project.org_id == context.org_id)  # ✅ multi-tenant isolation
    )

    if url:
        # Note: If 'url' is not a column on Snapshot, use DataSource.url
        query = query.filter(Snapshot.url == url)

    # ✅ FIX 3: Actually filter by the data_source_id when the frontend provides it
    if data_source_id:
        query = query.filter(Snapshot.data_source_id == data_source_id)

    snapshots = query.order_by(Snapshot.created_at.desc()).limit(limit).all()

    return [
        {
            "id": s.id,
            "url": getattr(
                s, "url", ""
            ),  # Safely fallback if url isn't on Snapshot directly
            "content_hash": s.content_hash,
            "created_at": s.created_at,
        }
        for s in snapshots
    ]


@router.get("/{snapshot_id}/diff")  
def get_snapshot_diff(
    snapshot_id: int,
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    """
    Spec §4.5: Dashboard diff viewer.
    Returns the diff data for a given snapshot, org-scoped.
    """
    from app.database.models.diff import Diff

    snapshot = (
        db.query(Snapshot)
        .join(DataSource, DataSource.id == Snapshot.data_source_id)
        .join(Project, Project.id == DataSource.project_id)
        .filter(Snapshot.id == snapshot_id, Project.org_id == context.org_id)
        .first()
    )

    if not snapshot:
        raise HTTPException(status_code=404, detail="Snapshot not found")

    diff = db.query(Diff).filter(Diff.new_snapshot_id == snapshot_id).first()

    if not diff:
        return {
            "snapshot_id": snapshot_id,
            "diff": None,
            "message": "No diff yet — this may be the first snapshot",
        }

    return {
        "snapshot_id": snapshot_id,
        "url": getattr(snapshot, "url", ""),
        "created_at": snapshot.created_at,
        "diff": {
            "added": diff.diff_data.get("added", []),
            "removed": diff.diff_data.get("removed", []),
            "modified": diff.diff_data.get("modified", []),
            "pricing_changes": diff.diff_data.get("pricing_changes", []),
            "feature_changes": diff.diff_data.get("feature_changes", []),
            "messaging_shift": diff.diff_data.get("messaging_shift"),
            "significance_score": diff.diff_data.get("significance_score", 0),
        },
    }
