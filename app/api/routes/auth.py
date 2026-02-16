from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.database.models.user import User
from app.database.models.organization import Organization
from app.database.models.membership import Membership
from app.auth.security import hash_password, verify_password
from app.auth.security import create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup")
def user_signup(email: str, password: str, org: str):
    db: Session = get_session()
    try:
        if db.query(User).filter(User.email == email).first():
            raise HTTPException(status_code=400, detail="Email already registered")

        # Check or create organization
        organization = db.query(Organization).filter(Organization.name == org).first()

        if not organization:
            organization = Organization(
                name=org,
                plan_type="free",
            )
            db.add(organization)
            db.flush()

        # Create user WITH org_id assigned
        user = User(
            email=email,
            password_hash=hash_password(password),
            org_id=organization.id,  # ✅ IMPORTANT FIX
        )

        db.add(user)
        db.flush()

        # Create membership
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
            }
        )

        return {"access_token": token}

    finally:
        db.close()


@router.post("/login")
def user_login(email: str, password: str):
    db: Session = get_session()
    try:
        user = db.query(User).filter(User.email == email).first()

        if not user or not verify_password(password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid credentials")

        membership = db.query(Membership).filter(Membership.user_id == user.id).first()

        if not membership:
            raise HTTPException(
                status_code=400, detail="User not linked to organization"
            )

        token = create_access_token(
            {
                "sub": str(user.id),
                "org_id": membership.organization_id,
            }
        )

        return {"access_token": token}

    finally:
        db.close()
