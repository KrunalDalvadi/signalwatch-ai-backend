from sqlalchemy import Column, Integer, String, Text, Float, ForeignKey, DateTime
from sqlalchemy.sql import func

from app.database.base import Base


class AIInsight(Base):
    __tablename__ = "ai_insights"

    id = Column(Integer, primary_key=True)

    diff_id = Column(
        Integer,
        ForeignKey("diffs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    summary = Column(Text, nullable=False)

    category = Column(String, nullable=False)
    change_type = Column(String, nullable=False)

    impact_level = Column(String, nullable=False)  # low / medium / high
    urgency_score = Column(Integer, nullable=False)  # 1–5

    strategic_implication = Column(Text, nullable=False)

    confidence = Column(Float, nullable=False)

    raw_ai_output = Column(Text, nullable=False)
    org_id = Column(Integer, ForeignKey("organizations.id"), index=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
