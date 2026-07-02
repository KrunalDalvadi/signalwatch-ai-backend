from contextlib import asynccontextmanager
import os
from fastapi import FastAPI
from fastapi.security import HTTPBearer
from fastapi.middleware.cors import CORSMiddleware


from app.core.scheduler import start_scheduler
from app.scrapers.page_scraper import close_browser

from app.api.routes.insights import router as insights_router
from app.api.routes.snapshots import router as snapshots_router
from app.api.routes.auth import router as auth_router
from app.api.routes.projects import router as projects_router
from app.api.routes.data_sources import router as data_sources_router
from app.api.routes.alerts import router as alerts_router
from app.api.routes.signals import router as signals_router
from app.api.routes.notifications import router as notifications_router
from app.api.routes.reports import router as reports_router
from app.api.routes.api_key_routes import router as api_key_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.current_user import router as current_user_router
from app.api.routes.billing import router as billing_router
from app.api.routes.public_api import router as public_api_router
from app.api.routes.notification_settings import router as notification_settings_router
from app.api.routes.competitors import router as competitors_router
from app.api.routes.legal import router as legal_router
from fastapi.staticfiles import StaticFiles


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    print("Scheduler started")
    yield
    print("Application shutdown")
    close_browser()


app = FastAPI(
    title="SignalWatch AI API",
    version="0.1.0",
    openapi_tags=[
        {"name": "auth", "description": "Authentication"},
        {"name": "default", "description": "Protected APIs"},
    ],
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        os.getenv("FRONTEND_URL", ""),  # your Vercel URL goes here as env var
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

bearer_scheme = HTTPBearer()

app.include_router(insights_router, prefix="/api")
app.include_router(snapshots_router)
app.include_router(auth_router)
app.include_router(projects_router, prefix="/api")
app.include_router(data_sources_router, prefix="/api")
app.include_router(alerts_router)
app.include_router(signals_router)
app.include_router(notifications_router)
app.include_router(reports_router)
app.include_router(api_key_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(current_user_router)
app.include_router(billing_router)
app.include_router(public_api_router)
app.include_router(notification_settings_router, prefix="/api")
app.include_router(competitors_router)
app.include_router(legal_router, prefix="/api")
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def root():
    return {"status": "SignalWatch AI backend running"}
