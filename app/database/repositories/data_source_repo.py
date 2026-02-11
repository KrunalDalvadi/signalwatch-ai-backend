from sqlalchemy.orm import Session
from app.database.models.data_source import DataSource


class DataSourceRepository:
    @staticmethod
    def get_by_id(db: Session, data_source_id: int) -> DataSource | None:
        return db.query(DataSource).filter(DataSource.id == data_source_id).first()
