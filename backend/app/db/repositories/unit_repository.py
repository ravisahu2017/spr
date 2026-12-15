from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db.models.building_floor import BuildingFloor
from app.db.models.unit import Unit, UnitStatus
from app.db.repositories.base import BaseRepository


class UnitRepository(BaseRepository[Unit]):
    """Database operations for project unit inventory and transactional locks."""

    def __init__(self, db: Session) -> None:
        super().__init__(Unit, db)

    def get_with_relations(self, unit_id: int) -> Unit | None:
        stmt = (
            select(Unit)
            .options(joinedload(Unit.floor), joinedload(Unit.hold_placed_by))
            .where(Unit.id == unit_id)
        )
        return self.db.scalar(stmt)

    def get_for_update(self, unit_id: int) -> Unit | None:
        """Fetch unit row with an exclusive row lock (SELECT ... FOR UPDATE)."""
        stmt = select(Unit).where(Unit.id == unit_id).with_for_update()
        return self.db.scalar(stmt)

    def get_by_project_and_number(
        self, project_id: int, unit_number: str
    ) -> Unit | None:
        stmt = select(Unit).where(
            Unit.project_id == project_id,
            Unit.unit_number == unit_number,
        )
        return self.db.scalar(stmt)

    def list_for_project(
        self,
        project_id: int,
        status: str | None = None,
        unit_type: str | None = None,
        facing: str | None = None,
    ) -> list[Unit]:
        stmt = (
            select(Unit)
            .join(BuildingFloor, Unit.floor_id == BuildingFloor.id)
            .options(joinedload(Unit.floor), joinedload(Unit.hold_placed_by))
            .where(Unit.project_id == project_id)
        )
        if status:
            stmt = stmt.where(Unit.status == status)
        if unit_type:
            stmt = stmt.where(Unit.unit_type == unit_type)
        if facing:
            stmt = stmt.where(Unit.facing == facing)
        stmt = stmt.order_by(
            BuildingFloor.sort_order.desc(),
            Unit.unit_number.asc(),
            Unit.id.asc(),
        )
        return list(self.db.scalars(stmt).all())

    def release_expired_holds(
        self, project_id: int | None = None, now: datetime | None = None
    ) -> int:
        """Revert expired ON_HOLD units back to AVAILABLE and clear hold metadata."""
        cutoff = now or datetime.now(timezone.utc)
        stmt = select(Unit).where(
            Unit.status == UnitStatus.ON_HOLD.value,
            Unit.hold_expires_at.is_not(None),
            Unit.hold_expires_at <= cutoff,
        )
        if project_id is not None:
            stmt = stmt.where(Unit.project_id == project_id)
        expired = list(self.db.scalars(stmt).all())
        if not expired:
            return 0
        for unit in expired:
            unit.status = UnitStatus.AVAILABLE.value
            unit.hold_prospect_name = None
            unit.hold_prospect_phone = None
            unit.hold_notes = None
            unit.hold_placed_by_user_id = None
            unit.hold_started_at = None
            unit.hold_expires_at = None
            self.db.add(unit)
        self.db.commit()
        return len(expired)

    def create_many(self, units: list[Unit]) -> list[Unit]:
        if not units:
            return []
        self.db.add_all(units)
        self.db.commit()
        for unit in units:
            self.db.refresh(unit)
        return units
