PLAN_LIMITS = {
    "free": {
        "competitors": 5,
        "reports": 50,
        "team_members": 3,
    },
    "pro": {
        "competitors": 50,
        "reports": 500,
        "team_members": 10,
    },
}


def check_limit(current, limit):
    if current >= limit:
        raise Exception("Plan limit reached")
