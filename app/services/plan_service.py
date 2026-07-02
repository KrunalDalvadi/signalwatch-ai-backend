

PLAN_LIMITS = {
    "free": {
        "competitors": 2,  
        "reports": 4,  
        "team_members": 1,
        "daily_tracking": False, 
        "alerts": False,  
        "exports": False,  
    },
    "pro": {
        "competitors": 20,
        "reports": 500,
        "team_members": 5,
        "daily_tracking": True,  
        "alerts": True,  
        "exports": True,  
    },
    "agency": {
        "competitors": 50,  
        "reports": 9999,
        "team_members": 999,  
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
