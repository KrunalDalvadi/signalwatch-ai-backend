from fastapi import APIRouter, Query, Depends
from sqlalchemy.orm import Session
from fastapi.security import HTTPBearer

from app.database.session import get_session
from app.database.models.ai_insight import AIInsight
from app.auth.dependencies import get_current_context

router = APIRouter(
    tags=["default"],
    dependencies=[Depends(HTTPBearer())],
)


@router.get("/insights")
def list_insights(
    min_urgency: int = Query(1, ge=1, le=5),
    limit: int = Query(20, le=100),
    ctx=Depends(get_current_context),
):
    db: Session = get_session()
    try:
        insights = (
            db.query(AIInsight)
            .filter(
                AIInsight.urgency_score >= min_urgency,
                AIInsight.org_id == ctx["org_id"],
            )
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
