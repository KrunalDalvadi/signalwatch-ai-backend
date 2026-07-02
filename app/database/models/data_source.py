# app/database/models/data_source.py
from sqlalchemy import Column, Float, Integer, String, ForeignKey, Boolean, DateTime
from sqlalchemy.sql import func
from app.database.base import Base
from sqlalchemy.orm import relationship


class DataSource(Base):
    __tablename__ = "data_sources"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)

    url = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    snapshots = relationship(
        "Snapshot", back_populates="data_source", cascade="all, delete-orphan"
    )
    project = relationship(
        "Project",
        back_populates="data_sources",
    )
    type = Column(String, default="page")

    frequency = Column(String, default="daily")

    last_crawled_at = Column(DateTime, nullable=True)
    last_status = Column(String, default="idle")
    error_message = Column(String, nullable=True)

    respect_robots = Column(Boolean, default=True)
    crawl_delay = Column(Float, default=2.0)
