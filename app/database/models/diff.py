# app/database/models/diff.py
from sqlalchemy import Column, Integer, ForeignKey, JSON, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database.base import Base


class Diff(Base):
    __tablename__ = "diffs"

    id = Column(Integer, primary_key=True)

    old_snapshot_id = Column(
        Integer,
        ForeignKey("snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )

    new_snapshot_id = Column(
        Integer,
        ForeignKey("snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )

    data_source_id = Column(Integer, ForeignKey("data_sources.id"), nullable=False)

    diff_data = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    old_snapshot = relationship("Snapshot", foreign_keys=[old_snapshot_id])

    new_snapshot = relationship("Snapshot", foreign_keys=[new_snapshot_id])

    data_source = relationship("DataSource")
