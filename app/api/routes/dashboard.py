from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta

from app.database.session import get_session
from app.database.models.ai_insight import AIInsight
from app.database.models.diff import Diff
from app.database.models.data_source import DataSource
from app.database.models.project import Project
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/overview")
def dashboard_overview(
    db: Session = Depends(get_session),
    ctx: CurrentContext = Depends(get_current_context),
):
    now = datetime.utcnow()
    seven_days_ago = now - timedelta(days=7)
    prev_seven_days = seven_days_ago - timedelta(days=7)

    # Base Join
    base = (
        db.query(AIInsight, Project.name.label("project_name"))
        .join(Diff, AIInsight.diff_id == Diff.id)
        .join(DataSource, Diff.data_source_id == DataSource.id)
        .join(Project, DataSource.project_id == Project.id)
        .filter(Project.org_id == ctx.org_id)
    )

    # ======================
    # FEED
    # ======================
    feed_rows = (
        base.order_by(
            AIInsight.urgency_score.desc(),
            AIInsight.created_at.desc(),
        )
        .limit(20)
        .all()
    )

    feed = []
    for insight, project_name in feed_rows:
        feed.append(
            {
                "id": insight.id,
                "summary": insight.summary,
                "category": insight.category,
                "change_type": insight.change_type,
                "impact_level": insight.impact_level,
                "urgency_score": insight.urgency_score,
                "confidence": insight.confidence,
                "created_at": insight.created_at,
                "competitor": project_name,
            }
        )

    # ======================
    # METRICS
    # ======================

    total_7 = base.filter(AIInsight.created_at >= seven_days_ago).count()

    total_prev_7 = base.filter(
        AIInsight.created_at >= prev_seven_days,
        AIInsight.created_at < seven_days_ago,
    ).count()

    # Trend %
    if total_prev_7 > 0:
        trend_percent = round(((total_7 - total_prev_7) / total_prev_7) * 100)
    else:
        trend_percent = 100 if total_7 > 0 else 0

    high_impact = base.filter(AIInsight.impact_level == "high").count()

    critical_alerts = base.filter(AIInsight.urgency_score >= 4).count()

    # Most active competitor
    most_active = (
        db.query(Project.name, func.count(AIInsight.id))
        .join(DataSource, Project.id == DataSource.project_id)
        .join(Diff, Diff.data_source_id == DataSource.id)
        .join(AIInsight, AIInsight.diff_id == Diff.id)
        .filter(Project.org_id == ctx.org_id)
        .group_by(Project.id)
        .order_by(func.count(AIInsight.id).desc())
        .first()
    )

    most_active_name = most_active[0] if most_active else None

    # ======================
    # CATEGORY GROUPING (for narrative)
    # ======================

    competitor_categories = (
        db.query(
            Project.name,
            AIInsight.category,
            func.count(AIInsight.id),
        )
        .join(DataSource, Project.id == DataSource.project_id)
        .join(Diff, Diff.data_source_id == DataSource.id)
        .join(AIInsight, AIInsight.diff_id == Diff.id)
        .filter(
            Project.org_id == ctx.org_id,
            AIInsight.created_at >= seven_days_ago,
        )
        .group_by(Project.name, AIInsight.category)
        .all()
    )

    narrative_parts = {}

    for name, category, count in competitor_categories:
        narrative_parts.setdefault(name, []).append(
            f"{count} {category.lower()} changes"
        )

    if most_active_name and most_active_name in narrative_parts:
        details = " and ".join(narrative_parts[most_active_name])
        weekly_summary = f"{most_active_name} released {details} in the past 7 days."
    else:
        weekly_summary = f"{total_7} competitive signals detected this week."

    return {
        "metrics": {
            "total_signals_7d": total_7,
            "high_impact_count": high_impact,
            "most_active_competitor": most_active_name,
            "critical_alerts": critical_alerts,
            "trend_percent": trend_percent,
        },
        "feed": feed,
        "weekly_summary": weekly_summary,
    }
