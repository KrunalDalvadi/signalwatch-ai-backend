from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from app.database.base import Base


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True)

    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)

    period_start = Column(DateTime(timezone=True), nullable=False)
    period_end = Column(DateTime(timezone=True), nullable=False)

    total_changes = Column(Integer, nullable=False)
    high_severity_count = Column(Integer, nullable=False)
    pricing_changes = Column(Integer, nullable=False)
    feature_changes = Column(Integer, nullable=False)
    messaging_changes = Column(Integer, nullable=False)

    pdf_path = Column(String, nullable=True)
    status = Column(String, default="processing", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
