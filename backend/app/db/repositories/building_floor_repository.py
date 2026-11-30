from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.building_floor import BuildingFloor
from app.db.repositories.base import BaseRepository


class BuildingFloorRepository(BaseRepository[BuildingFloor]):
    """Database operations for building floor hierarchies."""

    def __init__(self, db: Session) -> None:
        super().__init__(BuildingFloor, db)

    def list_for_project(self, project_id: int) -> list[BuildingFloor]:
        stmt = (
            select(BuildingFloor)
            .where(BuildingFloor.project_id == project_id)
            .order_by(BuildingFloor.sort_order.asc(), BuildingFloor.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def get_by_project_and_name(
        self, project_id: int, name: str
    ) -> BuildingFloor | None:
        stmt = select(BuildingFloor).where(
            BuildingFloor.project_id == project_id, BuildingFloor.name == name
        )
        return self.db.scalar(stmt)

    def create_many(self, floors: list[BuildingFloor]) -> list[BuildingFloor]:
        self.db.add_all(floors)
        self.db.commit()
        for floor in floors:
            self.db.refresh(floor)
        return floors
