# app/api/routes/legal.py
"""
Spec §10 Legal/Compliance:
Must include user responsibility clause — accessible to frontend
for display during onboarding and in settings.
"""
from fastapi import APIRouter

router = APIRouter(prefix="/legal", tags=["legal"])


@router.get("/responsibility")
def user_responsibility_clause():
    return {
        "title": "User Responsibility Policy",
        "version": "1.0",
        "content": (
            "By using SignalWatch AI, you agree that: "
            "(1) You are solely responsible for ensuring your use of this service complies "
            "with the terms of service of any website you monitor. "
            "(2) SignalWatch AI respects robots.txt directives by default. You may disable "
            "this on a per-source basis, but doing so is your responsibility. "
            "(3) You will not use SignalWatch AI to scrape websites in violation of applicable "
            "laws, including but not limited to the Computer Fraud and Abuse Act (CFAA) and "
            "the EU GDPR. "
            "(4) Anthropic and SignalWatch AI bear no liability for how monitoring data is used. "
            "(5) Crawl delay settings are provided to ensure respectful access to third-party sites. "
            "You agree to use reasonable crawl delays."
        ),
        "crawl_policy": {
            "robots_txt_respected_by_default": True,
            "user_can_disable_robots_respect": True,
            "default_crawl_delay_seconds": 2.0,
            "min_crawl_delay_seconds": 1.0,
        },
    }
