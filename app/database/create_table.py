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


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    print("Table created successfully.")
