from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.construction_stage import ConstructionStage
from app.db.repositories.base import BaseRepository


class ConstructionStageRepository(BaseRepository[ConstructionStage]):
    """Database operations for standardized construction stages."""

    def __init__(self, db: Session) -> None:
        super().__init__(ConstructionStage, db)

    def get_by_name(self, name: str) -> ConstructionStage | None:
        stmt = select(ConstructionStage).where(ConstructionStage.name == name)
        return self.db.scalar(stmt)

    def list_ordered(self) -> list[ConstructionStage]:
        stmt = select(ConstructionStage).order_by(
            ConstructionStage.sequence_order.asc(), ConstructionStage.id.asc()
        )
        return list(self.db.scalars(stmt).all())
