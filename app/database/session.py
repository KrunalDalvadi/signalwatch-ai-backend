import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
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


load_dotenv()


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if url:
        return url

    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB", "signalwatch-ai")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


engine = create_engine(
    get_database_url(),
    pool_size=20,
    max_overflow=40,
    pool_timeout=30,
    pool_recycle=1800,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_session():
    db = SessionLocal()
    try:
        return db
    finally:
        pass
