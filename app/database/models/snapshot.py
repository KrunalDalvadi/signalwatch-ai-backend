from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func

from app.database.base import Base


class Snapshot(Base):
    __tablename__ = "snapshots"

    id = Column(
        Integer,
        primary_key=True,
    )
    url = Column(String, nullable=False, index=True)
    content = Column(Text, nullable=False)
    content_hash = Column(String, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
