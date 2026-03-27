from app.database.session import SessionLocal
from app.database.models.organization import Organization
from app.database.models.user import User

db = SessionLocal()

org = db.query(Organization).first()
if not org:
    org = Organization(name="Default Org", plan_type="free")
    db.add(org)
    db.commit()
    db.refresh(org)

user = db.query(User).first()
if not user:
    user = User(
        email="test@example.com",
        password_hash="fakehashedpassword",
        org_id=org.id,
    )
    db.add(user)
    db.commit()

print("✅ Seed data created")
