import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.database.base import Base
from app.database.session import engine
from app.database.models.snapshot import Snapshot
from app.database.models.diff import Diff
from app.database.models.ai_insight import AIInsight
from app.database.models.user import User
from app.database.models.organization import Organization
from app.database.models.membership import Membership
from app.database.models.competitor import Competitor
from app.database.models.page import Page
from app.database.models.signal import Signal
from app.database.models.notification import Notification
from app.database.models.data_source import DataSource
from app.database.models.project import Project
from app.database.models.alert import Alert
from app.database.models.report import Report
from app.database.models.used_reset_token import UsedResetToken
from app.database.models.notification_settings import NotificationSettings


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    print("Table created successfully.")
