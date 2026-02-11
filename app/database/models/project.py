from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.database.base import Base
from sqlalchemy.orm import relationship


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)

    name = Column(String, nullable=False)
    domain = Column(String, nullable=False)
    tags = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    organization = relationship(
        "Organization",
        back_populates="projects",
    )
    data_sources = relationship(
        "DataSource",
        back_populates="project",
        cascade="all, delete-orphan",
    )
