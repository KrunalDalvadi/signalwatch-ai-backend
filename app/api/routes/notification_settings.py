from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.database.models.notification_settings import NotificationSettings
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext

router = APIRouter(prefix="/settings/notifications", tags=["Settings"])


@router.get("")
def get_notification_settings(
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):

    settings = (
        db.query(NotificationSettings)
        .filter(NotificationSettings.org_id == context.org_id)
        .first()
    )

    if not settings:
        settings = NotificationSettings(org_id=context.org_id)
        db.add(settings)
        db.commit()
        db.refresh(settings)

    return settings


@router.put("")
def update_notification_settings(
    weekly_digest: bool,
    pricing_changes: bool,
    new_competitor: bool,
    crawl_updates: bool,
    team_comments: bool,
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):

    settings = (
        db.query(NotificationSettings)
        .filter(NotificationSettings.org_id == context.org_id)
        .first()
    )

    settings.weekly_digest = weekly_digest
    settings.pricing_changes = pricing_changes
    settings.new_competitor = new_competitor
    settings.crawl_updates = crawl_updates
    settings.team_comments = team_comments

    db.commit()

    return {"message": "Notification preferences updated"}
