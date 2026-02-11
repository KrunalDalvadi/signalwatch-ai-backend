from sqlalchemy.orm import Session
from app.database.models.snapshot import Snapshot


class SnapshotRepository:

    @staticmethod
    def get_latest_by_page(db, page_id: int):
        return (
            db.query(Snapshot)
            .filter(Snapshot.page_id == page_id)
            .order_by(Snapshot.created_at.desc())
            .first()
        )

    @staticmethod
    def get_latest_by_url(db: Session, url: str) -> Snapshot | None:
        return (
            db.query(Snapshot)
            .filter(Snapshot.url == url)
            .order_by(Snapshot.created_at.desc())
            .first()
        )

    @staticmethod
    def create(db, page, data_source_id: int, content, content_hash):
        snapshot = Snapshot(
            page_id=page.id,
            data_source_id=data_source_id,
            url=page.url,
            content=content,
            content_hash=content_hash,
        )
        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)
        return snapshot
