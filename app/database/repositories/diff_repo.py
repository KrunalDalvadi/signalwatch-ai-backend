from sqlalchemy.orm import Session
from app.database.models.diff import Diff


class DiffRepository:
    @staticmethod
    def create(
        db: Session,
        old_snapshot_id: int,
        new_snapshot_id: int,
        data_source_id: int,
        diff_data: dict,
    ) -> Diff:
        diff = Diff(
            old_snapshot_id=old_snapshot_id,
            new_snapshot_id=new_snapshot_id,
            data_source_id=data_source_id,
            diff_data=diff_data,
        )
        db.add(diff)
        db.commit()
        db.refresh(diff)
        return diff
