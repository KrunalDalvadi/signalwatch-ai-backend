from fastapi import APIRouter, Query
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.database.models.ai_insight import AIInsight

router = APIRouter()


@router.get("/insights")
def list_insights(
    min_urgency: int = Query(1, ge=1, le=5),
    limit: int = Query(20, le=100),
):
    db: Session = get_session()
    try:
        insights = (
            db.query(AIInsight)
            .filter(AIInsight.urgency_score >= min_urgency)
            .order_by(AIInsight.created_at.desc())
            .limit(limit)
            .all()
        )

        return [
            {
                "id": i.id,
                "summary": i.summary,
                "category": i.category,
                "change_type": i.change_type,
                "impact_level": i.impact_level,
                "urgency_score": i.urgency_score,
                "confidence": i.confidence,
                "created_at": i.created_at,
            }
            for i in insights
        ]
    finally:
        db.close()
