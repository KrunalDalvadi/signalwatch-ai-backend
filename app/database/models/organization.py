from sqlalchemy import Column, Integer, String, DateTime, Text
from app.database.base import Base
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False, index=True)
    plan_type = Column(String, default="free")

    ai_provider = Column(String, default="openai")
    encrypted_api_key = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    projects = relationship(
        "Project",
        back_populates="organization",
        cascade="all, delete-orphan",
    )
