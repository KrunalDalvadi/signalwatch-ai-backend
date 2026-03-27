from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_session
from app.database.models.competitor import Competitor
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext

router = APIRouter(prefix="/api/competitors", tags=["competitors"])


@router.get("")
def list_competitors(
    db: Session = Depends(get_session),
    current_user: CurrentContext = Depends(get_current_context),
):
    return db.query(Competitor).filter(Competitor.org_id == current_user.org_id).all()
