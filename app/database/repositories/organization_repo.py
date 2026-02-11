from app.database.models.organization import Organization


class OrganizationRepository:

    @staticmethod
    def get_by_name(db, name: str):
        return db.query(Organization).filter(Organization.name == name).first()

    @staticmethod
    def create(db, name: str, plan_type: str = "free"):
        org = Organization(
            name=name,
            plan_type=plan_type,
        )
        db.add(org)
        db.flush()  # 👈 generates org.id
        return org

    def get_or_create(db, name: str):
        org = OrganizationRepository.get_by_name(db, name)
        if org:
            return org
        return OrganizationRepository.create(db, name)

    @staticmethod
    def get_by_id(db, org_id: int):
        return db.query(Organization).filter(Organization.id == org_id).first()
