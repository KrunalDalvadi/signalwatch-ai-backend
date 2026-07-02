from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.database.base import Base


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)

    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)

    competitor_id = Column(Integer, ForeignKey("competitors.id"), nullable=True)

    alert_type = Column(String, nullable=False)

    # ✅ NEW FIELD (REQUIRED)
    min_severity = Column(String, default="medium")
    recipient_email = Column(String, nullable=True)

    category = Column(String, nullable=True)
    page_url = Column(String, nullable=True)

    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
