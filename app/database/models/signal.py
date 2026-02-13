# models/signal.py
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime
from sqlalchemy.sql import func
from app.database.base import Base


class Signal(Base):
    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, index=True)

    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)

    insight_id = Column(Integer, ForeignKey("ai_insights.id"), nullable=True)
    diff_id = Column(Integer, ForeignKey("diffs.id"), nullable=False)

    severity = Column(String, index=True)  # low / medium / high / critical
    title = Column(String, nullable=False)
    summary = Column(String, nullable=False)

    acknowledged = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
