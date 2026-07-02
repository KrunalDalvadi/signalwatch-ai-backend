# app/database/session.py
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if url:
        return url
    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB", "signalwatch-ai")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


engine = create_engine(
    get_database_url(),
    pool_size=20,
    max_overflow=40,
    pool_timeout=30,
    pool_recycle=1800,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_session():
    """
    FastAPI dependency — use as Depends(get_session).
    Yields a session and closes it after the request.
    For background jobs, use SessionLocal() directly.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
