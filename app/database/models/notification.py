from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.database.base import Base


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)

    signal_id = Column(Integer, ForeignKey("signals.id"), nullable=False)
    channel = Column(String, nullable=False)  # email
    recipient = Column(String, nullable=False)

    status = Column(String, default="pending")  # pending / sent / failed
    error_message = Column(String, nullable=True)

    sent_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
