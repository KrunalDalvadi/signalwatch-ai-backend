from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.database.models.project import Project
from app.database.models.membership import Membership
from app.database.models.organization import Organization
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext
from app.services.plan_service import PLAN_LIMITS

router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/usage")
def get_usage(
    db: Session = Depends(get_session),
    context: CurrentContext = Depends(get_current_context),
):
    org = db.query(Organization).filter_by(id=context.org_id).first()

    competitors = db.query(Project).filter(Project.org_id == context.org_id).count()

    team_members = (
        db.query(Membership)
        .filter(Membership.organization_id == context.org_id)
        .count()
    )

    reports = 12

    limits = PLAN_LIMITS.get(org.plan_type)

    return {
        "plan": org.plan_type,
        "limits": limits,
        "usage": {
            "competitors": competitors,
            "reports": reports,
            "team_members": team_members,
        },
    }
