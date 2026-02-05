from app.database.models.competitor import Competitor


class CompetitorRepository:

    @staticmethod
    def get_by_domain(db, org_id: int, domain: str):
        return (
            db.query(Competitor)
            .filter(
                Competitor.org_id == org_id,
                Competitor.domain == domain,
            )
            .first()
        )

    @staticmethod
    def create(db, org_id: int, domain: str):
        competitor = Competitor(
            org_id=org_id,
            domain=domain,
        )
        db.add(competitor)
        db.flush()  # safe now
        return competitor

    @staticmethod
    def get_or_create(db, org_id: int, domain: str):
        existing = CompetitorRepository.get_by_domain(db, org_id, domain)
        if existing:
            return existing
        return CompetitorRepository.create(db, org_id, domain)
