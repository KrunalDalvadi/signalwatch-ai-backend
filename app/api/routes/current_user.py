from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database.session import get_session
from app.database.models.user import User
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext
from app.services.email_service import ensure_default_alert
from PIL import Image
import io
import os
import uuid

router = APIRouter(prefix="/users", tags=["users"])


class UpdateProfile(BaseModel):
    first_name: str
    last_name: str
    email: str


AVATAR_DIR = "static/avatars"
os.makedirs(AVATAR_DIR, exist_ok=True)

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
MAX_SIZE_BYTES = 5 * 1024 * 1024  # 5MB
OUTPUT_SIZE = (256, 256)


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
        "avatar_url": user.avatar_url,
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


@router.post("/me/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    # Validate content type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400, detail="Only JPEG, PNG, WebP, or GIF allowed"
        )

    contents = await file.read()

    if len(contents) > MAX_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="File too large (max 5MB)")

    # Resize & crop to square using Pillow
    try:
        img = Image.open(io.BytesIO(contents)).convert("RGB")
        # Center-crop to square
        w, h = img.size
        side = min(w, h)
        left = (w - side) // 2
        top = (h - side) // 2
        img = img.crop((left, top, left + side, top + side))
        img = img.resize(OUTPUT_SIZE, Image.LANCZOS)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image file")

    # Save file
    filename = f"{uuid.uuid4().hex}.jpg"
    filepath = os.path.join(AVATAR_DIR, filename)
    img.save(filepath, "JPEG", quality=85)

    # Delete old avatar if exists
    user = db.query(User).filter(User.id == context.user_id).first()
    if user.avatar_url:
        old_path = user.avatar_url.lstrip("/")
        if os.path.exists(old_path):
            os.remove(old_path)

    # Update user record
    avatar_url = f"/static/avatars/{filename}"
    user.avatar_url = avatar_url
    db.commit()

    return {"avatar_url": avatar_url}
