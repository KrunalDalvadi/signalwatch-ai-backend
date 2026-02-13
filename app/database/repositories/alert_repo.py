from sqlalchemy.orm import Session
from app.database.models.alert import Alert


class AlertRepository:

    @staticmethod
    def get_active_by_org(db: Session, org_id: int):
        return (
            db.query(Alert)
            .filter(Alert.org_id == org_id, Alert.is_active == True)
            .all()
        )
