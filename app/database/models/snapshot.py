# app/database/models/snapshot.py
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database.base import Base


class Snapshot(Base):
    __tablename__ = "snapshots"

    id = Column(Integer, primary_key=True)
    page_id = Column(Integer, ForeignKey("pages.id"), nullable=True)
    url = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    content_hash = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    data_source_id = Column(Integer, ForeignKey("data_sources.id"), nullable=False)

    page = relationship("Page", back_populates="snapshots")
    data_source = relationship("DataSource", back_populates="snapshots")
