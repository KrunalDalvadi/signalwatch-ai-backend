from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from openai import OpenAI

from app.database.session import get_session
from app.database.models.organization import Organization
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext
from app.core.encryption import encrypt_value

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.put("/api-key")
def update_api_key(
    api_key: str,
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    try:
        test_client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
        )
        test_client.models.list()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid API key")

    org = db.query(Organization).filter(Organization.id == context.org_id).first()

    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    org.encrypted_api_key = encrypt_value(api_key)
    db.commit()

    return {"message": "API key validated and saved securely"}


@router.get("/api-key/status")
def api_key_status(
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    org = db.query(Organization).filter(Organization.id == context.org_id).first()

    if not org:
        return {"configured": False}

    return {"configured": bool(org.encrypted_api_key)}
