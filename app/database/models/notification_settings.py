from sqlalchemy import Column, Integer, Boolean, ForeignKey
from app.database.base import Base


class NotificationSettings(Base):
    __tablename__ = "notification_settings"

    id = Column(Integer, primary_key=True)

    org_id = Column(Integer, ForeignKey("organizations.id"), unique=True)

    weekly_digest = Column(Boolean, default=True)
    pricing_changes = Column(Boolean, default=True)
    new_competitor = Column(Boolean, default=False)

    crawl_updates = Column(Boolean, default=True)
    team_comments = Column(Boolean, default=True)
