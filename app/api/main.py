from fastapi import FastAPI

from app.api.routes.insights import router as insights_router
from app.api.routes.snapshots import router as snapshots_router
from app.api.routes.auth import router as auth_router

app = FastAPI(title="SignalWatch AI API")

app.include_router(insights_router, prefix="/api")
app.include_router(snapshots_router, prefix="/api")
app.include_router(auth_router)


@app.get("/")
def root():
    return {"status": "SignalWatch AI backend running"}
