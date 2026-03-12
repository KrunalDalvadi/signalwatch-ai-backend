from fastapi import Header, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.database.models.organization import Organization
from app.core.encryption import decrypt_value


def get_org_from_api_key(
    x_api_key: str = Header(...),
    db: Session = Depends(get_session),
):

    orgs = db.query(Organization).all()

    for org in orgs:
        if not org.encrypted_api_key:
            continue

        if decrypt_value(org.encrypted_api_key) == x_api_key:
            return org

    raise HTTPException(status_code=401, detail="Invalid API key")
