from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database.session import get_session
from app.database.models.user import User
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext
from app.services.email_service import ensure_default_alert

router = APIRouter(prefix="/users", tags=["users"])


class UpdateProfile(BaseModel):
    first_name: str
    last_name: str
    email: str


@router.get("/me")
def get_me(
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    user = db.query(User).filter(User.id == context.user_id).first()

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    ensure_default_alert(db, context.org_id, context.email)
    return {
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
    }


@router.put("/me")
def update_me(
    payload: UpdateProfile,
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    user = db.query(User).filter(User.id == context.user_id).first()

    user.first_name = payload.first_name
    user.last_name = payload.last_name
    user.email = payload.email

    db.commit()

    return {"message": "Profile updated"}
