import secrets

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from openai import OpenAI

from app.database.session import get_session
from app.database.models.organization import Organization
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext
from app.core.encryption import encrypt_value, decrypt_value
from app.auth.rbac import require_owner

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("/api-key")
def get_api_key(
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    org = db.query(Organization).filter(Organization.id == context.org_id).first()

    if not org or not org.encrypted_api_key:
        return {"configured": False}

    decrypted = decrypt_value(org.encrypted_api_key)

    if decrypted.startswith("AIza"):
        masked = "AIza••••••••••••"
    elif decrypted.startswith("gsk_"):
        masked = "gsk_••••••••••••"
    else:
        masked = "sk-or-v1-••••••••••••"

    return {"configured": True, "masked_key": masked}


# Rolling keys is NOT supported
@router.post("/api-key/roll")
def roll_api_key(
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    raise HTTPException(
        status_code=400,
        detail="Rolling API keys is not supported. Please paste a valid API key.",
    )


@router.put("/api-key")
def update_api_key(
    api_key: str = Query(...),
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    if api_key.startswith("sk-or-"):
        # Validate OpenRouter key
        try:
            test_client = OpenAI(
                api_key=api_key, base_url="https://openrouter.ai/api/v1"
            )
            test_client.chat.completions.create(
                model="openai/gpt-4o-mini",
                messages=[{"role": "user", "content": "test"}],
                max_tokens=5,
            )
        except Exception as e:
            print(f"OpenRouter validation error: {e}")
            raise HTTPException(status_code=400, detail="Invalid OpenRouter API key")

    elif api_key.startswith("gsk_"):
        # Validate Groq key
        try:
            from openai import OpenAI as GroqClient

            groq = GroqClient(
                api_key=api_key,
                base_url="https://api.groq.com/openai/v1",
            )
            groq.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": "test"}],
                max_tokens=5,
            )
            print("✅ Groq key validated successfully")
        except Exception as e:
            print(f"Groq validation error: {e}")
            raise HTTPException(
                status_code=400,
                detail=f"Invalid Groq API key: {str(e)}",
            )

    elif api_key.startswith("AIza"):
        # Gemini — skip live validation (quota issues cause false 400s)
        # Just check format: Gemini keys are always 39 chars
        if len(api_key) < 35:
            raise HTTPException(status_code=400, detail="Invalid Gemini API key format")
        print("✅ Gemini key format accepted (no live validation)")

    else:
        raise HTTPException(
            status_code=400,
            detail="Unsupported key format. Use Groq (gsk_...), OpenRouter (sk-or-...), or Gemini (AIza...) key",
        )

    org = db.query(Organization).filter(Organization.id == context.org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    org.encrypted_api_key = encrypt_value(api_key)
    db.commit()

    return {"message": "API key validated and saved securely"}
