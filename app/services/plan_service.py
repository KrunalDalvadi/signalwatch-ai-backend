# app/services/plan_service.py

PLAN_LIMITS = {
    "free": {
        "competitors": 2,  # spec: free = 2 competitors
        "reports": 4,  # weekly only (~4/month)
        "team_members": 1,
        "daily_tracking": False,  # spec: free = weekly reports only
        "alerts": False,  # spec: free = no alerts
        "exports": False,  # spec: free = no exports
    },
    "pro": {
        "competitors": 20,
        "reports": 500,
        "team_members": 5,
        "daily_tracking": True,  # spec: pro = daily tracking
        "alerts": True,  # spec: pro = alerts
        "exports": True,  # spec: pro = exports
    },
    "agency": {
        "competitors": 50,  # spec: agency = 50+ domains
        "reports": 9999,
        "team_members": 999,  # spec: agency = team access
        "daily_tracking": True,
        "alerts": True,
        "exports": True,
    },
}


def check_limit(current: int, limit: int):
    if current >= limit:
        raise Exception("Plan limit reached")


def can_use_daily_tracking(plan_type: str) -> bool:
    return PLAN_LIMITS.get(plan_type, {}).get("daily_tracking", False)


def can_use_alerts(plan_type: str) -> bool:
    return PLAN_LIMITS.get(plan_type, {}).get("alerts", False)


def can_export(plan_type: str) -> bool:
    return PLAN_LIMITS.get(plan_type, {}).get("exports", False)
