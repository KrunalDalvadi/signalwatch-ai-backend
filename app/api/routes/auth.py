from datetime import datetime, timedelta

from fastapi import APIRouter, BackgroundTasks, HTTPException
import jwt
from pydantic import BaseModel
from sqlalchemy.orm import Session

from collections import defaultdict
import time


from app.database.models.used_reset_token import UsedResetToken
from app.database.session import get_session
from app.database.models.user import User
from app.database.models.organization import Organization
from app.database.models.membership import Membership
from app.auth.security import (
    ALGORITHM,
    SECRET_KEY,
    create_reset_token,
    hash_password,
    verify_password,
    decode_access_token,
)
from app.auth.security import create_access_token
from app.services.email_service import send_email

router = APIRouter(prefix="/auth", tags=["auth"])
reset_attempts = defaultdict(list)


class LoginRequest(BaseModel):
    email: str
    password: str
    remember_me: bool = False


@router.post("/signup")
def user_signup(email: str, password: str, org: str, first_name: str, last_name: str):
    db: Session = get_session()
    try:
        if db.query(User).filter(User.email == email).first():
            raise HTTPException(status_code=400, detail="Email already registered")

        organization = db.query(Organization).filter(Organization.name == org).first()

        if not organization:
            organization = Organization(
                name=org,
                plan_type="free",
            )
            db.add(organization)
            db.flush()

        user = User(
            email=email,
            first_name=first_name,
            last_name=last_name,
            password_hash=hash_password(password),
            org_id=organization.id,
        )

        db.add(user)
        db.flush()

        membership = Membership(
            user_id=user.id,
            organization_id=organization.id,
            role="owner",
        )
        db.add(membership)

        db.commit()

        token = create_access_token(
            {
                "sub": str(user.id),
                "org_id": str(organization.id),
                "email": user.email,
            }
        )

        return {"access_token": token}

    finally:
        db.close()


@router.post("/login")
def user_login(data: LoginRequest):
    db: Session = get_session()
    try:
        user = db.query(User).filter(User.email == data.email).first()

        if not user or not verify_password(data.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid credentials")

        membership = db.query(Membership).filter(Membership.user_id == user.id).first()

        if not membership:
            raise HTTPException(
                status_code=400, detail="User not linked to organization"
            )

        if data.remember_me:
            expires = timedelta(days=30)
        else:
            expires = timedelta(hours=1)

        token = create_access_token(
            {
                "sub": str(user.id),
                "org_id": membership.organization_id,
                "token_version": user.token_version,
                "email": user.email,
            },
            expires_delta=expires,
        )

        return {"access_token": token}

    finally:
        db.close()


@router.post("/forgot-password")
def forgot_password(email: str, background_tasks: BackgroundTasks):
    db: Session = get_session()
    try:
        # -------- RATE LIMITING --------
        now = time.time()
        attempts = reset_attempts[email]
        reset_attempts[email] = [t for t in attempts if now - t < 300]

        if len(reset_attempts[email]) >= 3:
            raise HTTPException(status_code=429, detail="Too many reset attempts")

        reset_attempts[email].append(now)
        # --------------------------------

        user = db.query(User).filter(User.email == email).first()

        if not user:
            raise HTTPException(status_code=404, detail="Email not registered")

        reset_token = create_reset_token(user.id)

        reset_link = f"http://localhost:5173/reset-password?token={reset_token}"

        subject = "Reset Your SignalWatch Password"

        body = f"""
<html>
<body>
<h2>Password Reset Request</h2>
<p>Click the button below to reset your password:</p>

<a href="{reset_link}" 
style="padding:10px 20px;background:#6366f1;color:white;text-decoration:none;border-radius:6px;">
Reset Password
</a>

<p>This link expires in 15 minutes.</p>
</body>
</html>
"""

        background_tasks.add_task(send_email, email, subject, body, None)

        return {"message": "Reset link sent to your email"}

    finally:
        db.close()


@router.post("/reset-password")
def reset_password(token: str, new_password: str):
    db: Session = get_session()
    try:
        if db.query(UsedResetToken).filter_by(token=token).first():
            raise HTTPException(status_code=400, detail="Token already used")

        payload = decode_access_token(token)

        if payload.get("type") != "password_reset":
            raise HTTPException(status_code=400, detail="Invalid reset token")

        user_id = payload.get("sub")
        user = db.query(User).filter(User.id == user_id).first()

        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        user.password_hash = hash_password(new_password)
        user.token_version += 1
        db.add(UsedResetToken(token=token))

        db.commit()

        return {"message": "Password updated successfully"}

    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    finally:
        db.close()


def create_reset_token(user_id: int):
    expire = datetime.utcnow() + timedelta(minutes=15)
    data = {
        "sub": str(user_id),
        "type": "password_reset",
        "exp": expire,
    }
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)
