from sqlalchemy import Column, Integer, String, ForeignKey
from app.database.base import Base


class Membership(Base):
    __tablename__ = "memberships"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, primary_key=True)
    organization_id = Column(
        Integer, ForeignKey("organizations.id"), nullable=False, primary_key=True
    )
    role = Column(String, default="owner")
