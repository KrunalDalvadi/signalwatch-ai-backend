# app/api/main.py
from fastapi import FastAPI
from fastapi.security import HTTPBearer
from app.api.routes.insights import router as insights_router
from app.api.routes.snapshots import router as snapshots_router
from app.api.routes.auth import router as auth_router
from app.api.routes.projects import router as projects_router
from app.api.routes.data_sources import router as data_sources_router

app = FastAPI(
    title="SignalWatch AI API",
    version="0.1.0",
    openapi_tags=[
        {"name": "auth", "description": "Authentication"},
        {"name": "default", "description": "Protected APIs"},
    ],
)

bearer_scheme = HTTPBearer()

app.include_router(insights_router, prefix="/api")
app.include_router(snapshots_router, prefix="/api")
app.include_router(auth_router)
app.include_router(projects_router, prefix="/api")
app.include_router(data_sources_router, prefix="/api")


@app.get("/")
def root():
    return {"status": "SignalWatch AI backend running"}
