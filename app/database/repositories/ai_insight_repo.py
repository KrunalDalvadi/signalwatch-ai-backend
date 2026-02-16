from sqlalchemy.orm import Session
from app.database.models.ai_insight import AIInsight


class AIInsightRepository:

    @staticmethod
    def create(
        db: Session,
        diff_id: int,
        summary: str,
        category: str,
        org_id: int,
        change_type: str,
        impact_level: str,
        urgency_score: int,
        strategic_implication: str,
        confidence: float,
        raw_ai_output: str,
    ) -> AIInsight:
        insight = AIInsight(
            diff_id=diff_id,
            summary=summary,
            org_id=org_id,
            category=category,
            change_type=change_type,
            impact_level=impact_level,
            urgency_score=urgency_score,
            strategic_implication=strategic_implication,
            confidence=confidence,
            raw_ai_output=raw_ai_output,
        )
        db.add(insight)

        db.commit()
        db.refresh(insight)
        return insight
