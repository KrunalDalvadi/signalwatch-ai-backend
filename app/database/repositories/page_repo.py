from sqlalchemy.orm import Session
from app.database.models.page import Page


class PageRepository:

    @staticmethod
    def get_by_url(db: Session, url: str):
        return db.query(Page).filter(Page.url == url).first()

    @staticmethod
    def get_or_create(db, competitor_id: int, url: str):
        page = (
            db.query(Page)
            .filter(Page.competitor_id == competitor_id)
            .filter(Page.url == url)
            .first()
        )

        if page:
            return page

        page = Page(
            competitor_id=competitor_id,
            url=url,
        )
        db.add(page)
        db.commit()
        db.refresh(page)
        return page
