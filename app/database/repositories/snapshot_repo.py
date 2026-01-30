from sqlalchemy.orm import Session
from app.database.models.snapshot import Snapshot


class SnapshotRepository:

    @staticmethod
    def get_latest_by_url(db: Session, url: str) -> Snapshot | None:
        return (
            db.query(Snapshot)
            .filter(Snapshot.url == url)
            .order_by(Snapshot.created_at.desc())
            .first()
        )

    @staticmethod
    def create(db: Session, url: str, content: str, content_hash: str) -> Snapshot:
        snapshot = Snapshot(
            url=url,
            content=content,
            content_hash=content_hash,
        )
        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)
        return snapshot
