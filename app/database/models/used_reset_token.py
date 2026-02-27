from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from app.database.base import Base


class UsedResetToken(Base):
    __tablename__ = "used_reset_tokens"

    id = Column(Integer, primary_key=True)
    token = Column(String, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
