from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.database.models.membership import Membership


def require_owner(db: Session, user_id: int, org_id: int):
    membership = (
        db.query(Membership)
        .filter(Membership.user_id == user_id, Membership.organization_id == org_id)
        .first()
    )

    if not membership or membership.role != "owner":
        raise HTTPException(
            status_code=403, detail="Only organization owners can perform this action"
        )
