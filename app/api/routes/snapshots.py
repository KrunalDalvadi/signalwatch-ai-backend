from fastapi import APIRouter, Query
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.database.models.snapshot import Snapshot

router = APIRouter()


@router.get("/snapshots")
def list_snapshots(
    url: str | None = None,
    limit: int = Query(20, le=100),
):
    db: Session = get_session()
    try:
        query = db.query(Snapshot)

        if url:
            query = query.filter(Snapshot.url == url)

        snapshots = query.order_by(Snapshot.created_at.desc()).limit(limit).all()

        return [
            {
                "id": s.id,
                "url": s.url,
                "created_at": s.created_at,
            }
            for s in snapshots
        ]
    finally:
        db.close()
